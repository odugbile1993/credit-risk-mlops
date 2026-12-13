"""
Tests for borrower validation and the decision threshold.
"""

import pytest

from src.config import DECISION_THRESHOLD
from src.exceptions import InvalidBorrowerError
from src.predictor import predict
from src.preprocessing import prepare_input
from src.schemas import Borrower
from src.validation import validate_borrower


def make_borrower(**overrides):
    values = dict(
        revolving_utilization=0.5,
        age=35,
        past_due_30_59=0,
        debt_ratio=0.4,
        monthly_income=5000,
        open_credit_lines=5,
        times_90_days_late=0,
        real_estate_loans=1,
        past_due_60_89=0,
        dependents=2,
    )
    values.update(overrides)
    return Borrower(**values)


def test_valid_borrower_passes():
    borrower = make_borrower()

    assert validate_borrower(borrower) is borrower


@pytest.mark.parametrize(
    "overrides",
    [
        {"age": 10},
        {"age": 200},
        {"monthly_income": -1},
        {"dependents": -2},
        {"debt_ratio": None},
    ],
)
def test_invalid_borrower_is_rejected(overrides):
    with pytest.raises(InvalidBorrowerError):
        validate_borrower(make_borrower(**overrides))


def test_prediction_uses_decision_threshold():
    input_df = prepare_input(make_borrower())

    result = predict(input_df)

    assert result.prediction == int(
        result.probability >= DECISION_THRESHOLD
    )

    # A threshold of zero flags every borrower.
    assert predict(input_df, threshold=0.0).prediction == 1

    # A threshold above one flags nobody.
    assert predict(input_df, threshold=1.01).prediction == 0
