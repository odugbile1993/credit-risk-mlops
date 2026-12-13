"""
OpenFraudLabs Credit Decision Demo.

A Streamlit front end for the borrower
evaluation pipeline.

Run locally:

    streamlit run app/streamlit_app.py
"""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Make the project root importable when Streamlit
# runs this file directly.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DECISION_THRESHOLD  # noqa: E402
from src.evaluation_service import EvaluationService  # noqa: E402
from src.exceptions import CreditRiskError  # noqa: E402
from src.schemas import Borrower  # noqa: E402

st.set_page_config(
    page_title="OpenFraudLabs Credit Decision Demo",
    page_icon="🔎",
    layout="wide",
)


@st.cache_resource
def get_service() -> EvaluationService:
    """Load the model and explainer once."""

    return EvaluationService()


st.title("Explainable Credit Decision Demo")
st.caption(
    "Enter a borrower's details to get a default-risk prediction, "
    "policy alerts, the reasons behind the score and a lending "
    "recommendation. Demo only: not for real lending decisions."
)

with st.sidebar:
    st.header("Borrower details")

    monthly_income = st.number_input(
        "Monthly income", min_value=0.0, value=5000.0, step=100.0
    )
    age = st.number_input("Age", min_value=18, max_value=120, value=35)
    dependents = st.number_input("Number of dependents", min_value=0, value=2)
    debt_ratio = st.number_input(
        "Debt ratio (monthly debt / income)",
        min_value=0.0,
        value=0.40,
        step=0.05,
    )
    revolving_utilization = st.number_input(
        "Credit utilization (0.5 = 50%)",
        min_value=0.0,
        value=0.50,
        step=0.05,
    )
    open_credit_lines = st.number_input(
        "Open credit lines and loans", min_value=0, value=5
    )
    real_estate_loans = st.number_input(
        "Real estate loans", min_value=0, value=1
    )
    past_due_30_59 = st.number_input(
        "Times 30 to 59 days late", min_value=0, value=0
    )
    past_due_60_89 = st.number_input(
        "Times 60 to 89 days late", min_value=0, value=0
    )
    times_90_days_late = st.number_input(
        "Times 90+ days late", min_value=0, value=0
    )

    submitted = st.button("Evaluate borrower", type="primary")

if not submitted:
    st.info("Fill in the borrower details on the left, then press Evaluate borrower.")
    st.stop()

borrower = Borrower(
    revolving_utilization=float(revolving_utilization),
    age=int(age),
    past_due_30_59=int(past_due_30_59),
    debt_ratio=float(debt_ratio),
    monthly_income=float(monthly_income),
    open_credit_lines=int(open_credit_lines),
    times_90_days_late=int(times_90_days_late),
    real_estate_loans=int(real_estate_loans),
    past_due_60_89=int(past_due_60_89),
    dependents=int(dependents),
)

try:
    report = get_service().evaluate(borrower, top_n=5)
except CreditRiskError as error:
    st.error(f"Could not evaluate this borrower: {error}")
    st.stop()

# -----------------------------------------------------
# Decision summary
# -----------------------------------------------------

col1, col2, col3 = st.columns(3)

col1.metric("Recommendation", report.recommendation)
col2.metric(
    "Probability of default",
    f"{report.prediction.probability:.1%}",
)
col3.metric("Risk band", report.prediction.risk_band)

if report.recommendation == "Approve":
    st.success("This borrower meets the policy for approval.")
elif report.recommendation == "Manual Review":
    st.warning("This borrower should be reviewed by a credit officer.")
else:
    st.error("This borrower does not meet the credit policy.")

st.caption(
    f"Borrowers are flagged as likely defaulters at a probability of "
    f"{DECISION_THRESHOLD:.0%} or more."
)

# -----------------------------------------------------
# Explanations
# -----------------------------------------------------

st.subheader("Why the model scored it this way")

explanations = pd.DataFrame(
    [
        {
            "Feature": e.feature,
            "Contribution": e.contribution,
            "Direction": e.direction,
            "Explanation": e.description,
        }
        for e in report.explanations
    ]
)

st.bar_chart(
    explanations.set_index("Feature")["Contribution"],
    horizontal=True,
)
st.caption(
    "SHAP contributions: bars to the right push the predicted risk up, "
    "bars to the left pull it down."
)
st.dataframe(explanations, hide_index=True, width="stretch")

# -----------------------------------------------------
# Policy alerts
# -----------------------------------------------------

st.subheader("Policy alerts")

if not report.alerts:
    st.write("No policy alerts for this borrower.")

for alert in report.alerts:
    message = (
        f"**{alert.rule_id}: {alert.title}** ({alert.category})\n\n"
        f"{alert.reason}"
    )
    if alert.severity == "critical":
        st.error(message)
    elif alert.severity == "warning":
        st.warning(message)
    else:
        st.info(message)
