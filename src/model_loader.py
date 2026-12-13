"""
Model loading utilities.

This module is responsible for locating and loading
the trained machine learning model.
"""

from functools import lru_cache

import joblib

from src.config import MODEL_PATH
from src.exceptions import ModelNotFoundError


@lru_cache(maxsize=1)
def load_model():
    """
    Load the trained machine learning model.

    The model is loaded from disk once and then
    reused for every prediction.

    Returns
    -------
    object
        Loaded machine learning model.
    """

    if not MODEL_PATH.exists():
        raise ModelNotFoundError(
            f"Model file not found: {MODEL_PATH}"
        )

    return joblib.load(MODEL_PATH)
