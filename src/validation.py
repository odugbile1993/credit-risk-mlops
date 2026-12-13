"""
Borrower input validation.

Checks that borrower data is complete and within
sensible ranges before it reaches the model.
"""

import math

from src.exceptions import InvalidBorrowerError
from src.schemas import Borrower

MIN_AGE = 18
MAX_AGE = 120


def validate_borrower(borrower: Borrower) -> Borrower:
    """
    Validate borrower information.

    Raises
    ------
    InvalidBorrowerError
        If any field is missing or out of range.
    """

    errors = []

    for name, value in vars(borrower).items():
        if value is None or (
            isinstance(value, float) and math.isnan(value)
        ):
            errors.append(f"{name} is missing")

    if errors:
        raise InvalidBorrowerError("; ".join(errors))

    if not MIN_AGE <= borrower.age <= MAX_AGE:
        errors.append(
            f"age must be between {MIN_AGE} and {MAX_AGE}"
        )

    non_negative = [
        "revolving_utilization",
        "past_due_30_59",
        "debt_ratio",
        "monthly_income",
        "open_credit_lines",
        "times_90_days_late",
        "real_estate_loans",
        "past_due_60_89",
        "dependents",
    ]

    for name in non_negative:
        if getattr(borrower, name) < 0:
            errors.append(f"{name} cannot be negative")

    if errors:
        raise InvalidBorrowerError("; ".join(errors))

    return borrower
