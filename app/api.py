"""
OpenFraudLabs Credit Decision API.

A FastAPI service that exposes the borrower
evaluation pipeline over HTTP.

Run locally:

    uvicorn app.api:app --reload
"""

from dataclasses import asdict
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.config import (
    DECISION_THRESHOLD,
    LOW_RISK_THRESHOLD,
    MEDIUM_RISK_THRESHOLD,
    MODEL_PATH,
    PROJECT_ROOT,
)
from src.evaluation_service import EvaluationService
from src.exceptions import CreditRiskError, InvalidBorrowerError
from src.schemas import Borrower

VERSION = (PROJECT_ROOT / "VERSION").read_text().strip()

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


# -----------------------------------------------------
# Service
# -----------------------------------------------------


@lru_cache(maxsize=1)
def get_service() -> EvaluationService:
    """Create the evaluation service once and reuse it."""

    return EvaluationService()


# -----------------------------------------------------
# Endpoints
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
    """Liveness check."""

    return {
        "status": "ok",
        "model_available": Path(MODEL_PATH).exists(),
    }


@app.get("/model-info")
def model_info():
    """Model and decision policy settings."""

    model = get_service().explainer.model

    return {
        "model_type": type(model).__name__,
        "model_file": Path(MODEL_PATH).name,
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


@app.post("/evaluate", response_model=DecisionResponse)
def evaluate(
    request: BorrowerRequest,
    top_n: int = 3,
):
    """
    Evaluate a borrower and return the lending decision,
    policy alerts and the top SHAP explanations.
    """

    if not 1 <= top_n <= 10:
        raise HTTPException(
            status_code=422,
            detail="top_n must be between 1 and 10",
        )

    borrower = Borrower(**request.model_dump())

    try:
        report = get_service().evaluate(borrower, top_n=top_n)
    except InvalidBorrowerError as error:
        raise HTTPException(status_code=422, detail=str(error))
    except CreditRiskError as error:
        raise HTTPException(status_code=500, detail=str(error))

    return asdict(report)
