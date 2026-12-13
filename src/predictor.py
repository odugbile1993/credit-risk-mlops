"""
Prediction service.

This module performs credit risk prediction
using the trained machine learning model.
"""

from src.config import DECISION_THRESHOLD
from src.exceptions import PredictionError
from src.model_loader import load_model
from src.risk import classify_risk
from src.schemas import PredictionResult


def predict(
    input_df,
    threshold: float = DECISION_THRESHOLD,
) -> PredictionResult:
    """
    Predict borrower default risk.

    Parameters
    ----------
    input_df : pandas.DataFrame
    threshold : float, optional
        Probability at or above which the borrower
        is flagged as a likely defaulter.

    Returns
    -------
    PredictionResult
    """

    model = load_model()

    try:
        probability = float(
            model.predict_proba(input_df)[0][1]
        )
    except Exception as error:
        raise PredictionError(
            f"Prediction failed: {error}"
        ) from error

    prediction = int(probability >= threshold)

    risk_band = classify_risk(probability)

    return PredictionResult(
        prediction=prediction,
        probability=probability,
        risk_band=risk_band,
    )
