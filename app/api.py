"""
OpenFraudLabs Credit Decision API.

A FastAPI service that exposes the borrower
evaluation pipeline over HTTP.

Run locally:

    uvicorn app.api:app --reload

Configuration (environment variables):

    CREDIT_API_KEYS          client_name:key pairs, comma separated
    CREDIT_API_REQUIRE_KEY   set to 1 to refuse requests if no keys are set
    CREDIT_API_RATE_LIMIT    requests per client per minute (default 60)
"""

import time
import uuid
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.rate_limit import limiter
from app.security import require_api_key
from src.config import (
    DECISION_THRESHOLD,
    LOW_RISK_THRESHOLD,
    MEDIUM_RISK_THRESHOLD,
    MODEL_PATH,
    PROJECT_ROOT,
)
from src.evaluation_service import EvaluationService
from src.exceptions import CreditRiskError, InvalidBorrowerError
from src.logger import logger
from src.schemas import Borrower

VERSION = (PROJECT_ROOT / "VERSION").read_text().strip()
MAX_BATCH_SIZE = 100

app = FastAPI(
    title="OpenFraudLabs Credit Decision API",
    description=(
        "Explainable credit risk decisions: a machine learning "
        "prediction, policy alerts, SHAP explanations and a final "
        "lending recommendation for each borrower."
    ),
    version=VERSION,
)


# -----------------------------------------------------
# Request and response models
# -----------------------------------------------------


class BorrowerRequest(BaseModel):
    """Borrower information sent to the API."""

    revolving_utilization: float = Field(
        ..., ge=0, description="Share of revolving credit in use (0.5 = 50%)"
    )
    age: int = Field(..., ge=18, le=120)
    past_due_30_59: int = Field(
        ..., ge=0, description="Times 30 to 59 days past due"
    )
    debt_ratio: float = Field(
        ..., ge=0, description="Monthly debt payments divided by income"
    )
    monthly_income: float = Field(..., ge=0)
    open_credit_lines: int = Field(..., ge=0)
    times_90_days_late: int = Field(..., ge=0)
    real_estate_loans: int = Field(..., ge=0)
    past_due_60_89: int = Field(
        ..., ge=0, description="Times 60 to 89 days past due"
    )
    dependents: int = Field(..., ge=0)

    model_config = {
        "json_schema_extra": {
            "example": {
                "revolving_utilization": 0.5,
                "age": 35,
                "past_due_30_59": 0,
                "debt_ratio": 0.4,
                "monthly_income": 5000,
                "open_credit_lines": 5,
                "times_90_days_late": 0,
                "real_estate_loans": 1,
                "past_due_60_89": 0,
                "dependents": 2,
            }
        }
    }


class BatchRequest(BaseModel):
    """Several borrowers to evaluate in one call."""

    borrowers: list[BorrowerRequest] = Field(
        ..., min_length=1, max_length=MAX_BATCH_SIZE
    )


class PredictionResponse(BaseModel):
    prediction: int
    probability: float
    risk_band: str


class AlertResponse(BaseModel):
    rule_id: str
    category: str
    severity: str
    title: str
    reason: str
    icon: str


class ExplanationResponse(BaseModel):
    feature: str
    contribution: float
    direction: str
    description: str


class DecisionResponse(BaseModel):
    recommendation: str
    approved: bool
    prediction: PredictionResponse
    alerts: list[AlertResponse]
    explanations: list[ExplanationResponse]
    request_id: str | None = None
    api_version: str | None = None


class BatchResponse(BaseModel):
    count: int
    results: list[DecisionResponse]
    request_id: str | None = None
    api_version: str | None = None


# -----------------------------------------------------
# Request IDs, logging and error format
# -----------------------------------------------------


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Give every request an ID and log its outcome."""

    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id

    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000

    response.headers["X-Request-ID"] = request_id

    logger.info(
        "request_id=%s method=%s path=%s status=%d duration_ms=%.1f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )

    return response


def _error(request: Request, status: int, code: str, message, headers=None):
    return JSONResponse(
        status_code=status,
        headers=headers,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": getattr(request.state, "request_id", None),
            }
        },
    )


ERROR_CODES = {
    401: "unauthorized",
    404: "not_found",
    422: "invalid_request",
    429: "rate_limited",
    500: "internal_error",
    503: "unavailable",
}


@app.exception_handler(HTTPException)
async def http_error(request: Request, error: HTTPException):
    return _error(
        request,
        error.status_code,
        ERROR_CODES.get(error.status_code, "error"),
        error.detail,
        headers=error.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    details = [
        {
            "field": ".".join(str(part) for part in item["loc"][1:]),
            "problem": item["msg"],
        }
        for item in error.errors()
    ]
    return _error(request, 422, "invalid_request", details)


# -----------------------------------------------------
# Service
# -----------------------------------------------------


@lru_cache(maxsize=1)
def get_service() -> EvaluationService:
    """Create the evaluation service once and reuse it."""

    return EvaluationService()


def _evaluate_one(request: BorrowerRequest, top_n: int) -> dict:
    borrower = Borrower(**request.model_dump())

    try:
        report = get_service().evaluate(borrower, top_n=top_n)
    except InvalidBorrowerError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except CreditRiskError as error:
        raise HTTPException(status_code=500, detail=str(error))

    return asdict(report)


def _check_top_n(top_n: int):
    if not 1 <= top_n <= 10:
        raise HTTPException(
            status_code=422,
            detail="top_n must be between 1 and 10",
        )


# -----------------------------------------------------
# Open endpoints
# -----------------------------------------------------


@app.get("/")
def root():
    """Service summary."""

    return {
        "service": "OpenFraudLabs Credit Decision API",
        "version": VERSION,
        "docs": "/docs",
    }


@app.get("/health")
def health():
    """Liveness check. No API key needed."""

    return {
        "status": "ok",
        "model_available": Path(MODEL_PATH).exists(),
    }


# -----------------------------------------------------
# Version 1 endpoints (API key required when keys are set)
# -----------------------------------------------------

v1 = APIRouter(prefix="/v1", tags=["v1"])


@v1.get("/model-info")
def model_info(client: str = Depends(require_api_key)):
    """Model and decision policy settings."""

    limiter.check(client)

    model = get_service().explainer.model

    return {
        "model_type": type(model).__name__,
        "model_file": Path(MODEL_PATH).name,
        "api_version": VERSION,
        "decision_threshold": DECISION_THRESHOLD,
        "risk_bands": {
            "Low Risk": f"probability < {LOW_RISK_THRESHOLD}",
            "Moderate Risk": (
                f"{LOW_RISK_THRESHOLD} <= probability "
                f"< {MEDIUM_RISK_THRESHOLD}"
            ),
            "High Risk": f"probability >= {MEDIUM_RISK_THRESHOLD}",
        },
    }


@v1.post("/evaluate", response_model=DecisionResponse)
def evaluate(
    body: BorrowerRequest,
    request: Request,
    top_n: int = 3,
    client: str = Depends(require_api_key),
):
    """
    Evaluate one borrower and return the lending decision,
    policy alerts and the top SHAP explanations.
    """

    _check_top_n(top_n)
    limiter.check(client)

    result = _evaluate_one(body, top_n)
    result["request_id"] = request.state.request_id
    result["api_version"] = VERSION

    return result


@v1.post("/evaluate/batch", response_model=BatchResponse)
def evaluate_batch(
    body: BatchRequest,
    request: Request,
    top_n: int = 3,
    client: str = Depends(require_api_key),
):
    """
    Evaluate up to 100 borrowers in one call. Results are
    returned in the same order as the borrowers sent. Each
    borrower counts as one request against the rate limit.
    """

    _check_top_n(top_n)
    limiter.check(client, cost=len(body.borrowers))

    results = [_evaluate_one(item, top_n) for item in body.borrowers]

    return {
        "count": len(results),
        "results": results,
        "request_id": request.state.request_id,
        "api_version": VERSION,
    }


app.include_router(v1)


# -----------------------------------------------------
# Unversioned aliases kept for the v0.5.0 prototype.
# New integrations should use the /v1 paths.
# -----------------------------------------------------

app.add_api_route(
    "/model-info", model_info, methods=["GET"], deprecated=True
)
app.add_api_route(
    "/evaluate",
    evaluate,
    methods=["POST"],
    response_model=DecisionResponse,
    deprecated=True,
)
