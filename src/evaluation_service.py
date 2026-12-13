"""
Evaluation Service.

Runs the complete borrower evaluation pipeline.
"""

from src.business_rules import check_credit_policy
from src.decision_engine import generate_decision
from src.explainability.explainer import ExplainerService
from src.logger import logger
from src.predictor import predict
from src.preprocessing import prepare_input
from src.schemas import Borrower, DecisionReport
from src.validation import validate_borrower


class EvaluationService:
    """
    Coordinates the complete
    borrower evaluation workflow.
    """

    def __init__(self):
        self.explainer = ExplainerService()

    def evaluate(
        self,
        borrower: Borrower,
        top_n: int = 3,
    ) -> DecisionReport:
        """
        Evaluate a borrower from
        start to finish.
        """

        # Validate input
        validate_borrower(borrower)

        # Prepare model input
        input_df = prepare_input(borrower)

        # Machine Learning prediction
        prediction = predict(input_df)

        # Business policy
        alerts = check_credit_policy(borrower)

        # Explainability
        explanations = self.explainer.top_features(
            input_df,
            top_n=top_n,
        )

        # Final decision
        report = generate_decision(
            prediction=prediction,
            alerts=alerts,
            explanations=explanations,
        )

        logger.info(
            "Evaluated borrower | probability=%.4f | band=%s | "
            "recommendation=%s | alerts=%d",
            prediction.probability,
            prediction.risk_band,
            report.recommendation,
            len(alerts),
        )

        return report
