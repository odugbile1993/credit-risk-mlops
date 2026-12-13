# Enterprise Roadmap: from prototype to a paid API

This document sets out what has to be true before the Credit Decision
Engine can be sold to lenders as an API, and the order to build it in.

## Where we are (v0.5.0)

Working today:

- A decision pipeline: prediction, policy rules, SHAP explanations, recommendation
- A REST API and a demo app that run locally or in Docker
- Automated tests on every push

Not yet in place, and required before a paying customer can use it:

| Gap | Why it matters |
|---|---|
| The model is trained on a public dataset | It does not reflect any customer's borrowers, products or market. Scores are not valid for real lending. |
| No authentication | Anyone who can reach the API can call it. |
| No per-customer separation | One model, one policy and one threshold for everyone. |
| No audit trail | Lenders must be able to show a regulator why each decision was made. |
| No monitoring | Nobody would know if the model drifted or the service went down. |
| No hosted environment | It only runs on a developer's machine. |

## Phase 1: Secure hosted API (v0.6)

Goal: a pilot partner can call the API safely over the internet.

- API keys per customer, sent in a request header
- Rate limits and request size limits per key
- HTTPS-only hosting with a staging and a production environment
- Request IDs and structured logs for every call
- Versioned endpoints (`/v1/evaluate`) so changes never break integrations
- Batch endpoint to score many borrowers in one request
- Clear error format and published API reference

## Phase 2: Decisions a lender can defend (v0.7)

Goal: every decision can be reproduced and explained later.

- Decision log: inputs, model version, threshold, alerts, explanations and outcome for each call
- Model registry with versioning, so a decision can be traced to the exact model
- Experiment tracking (MLflow) for training runs
- Probability calibration, so a score of 20% means roughly 20% of such borrowers default
- Fairness and bias report for each model release
- Model card documenting data, performance and limits

## Phase 3: Fit to each customer (v0.8)

Goal: the engine works on the customer's own portfolio.

- Training pipeline for a customer's historical loan data
- Per-customer configuration: policy rules, risk bands and decision threshold
- Configurable input schema, since lenders hold different fields
- Champion and challenger testing before a new model goes live
- Backtesting report on the customer's own data

## Phase 4: Run it reliably (v0.9)

Goal: the service can be trusted in production.

- Monitoring: latency, error rate, score distribution and data drift, with alerts
- Scheduled retraining and a controlled release process
- Load testing and a stated performance target
- Backups, incident process and a status page
- Security review, dependency scanning and secrets management
- Data protection: encryption, retention limits and compliance with the Nigeria Data Protection Act (and GDPR where customers need it)

## Phase 5: Sell it (v1.0)

Goal: a customer can sign up, integrate and pay.

- Customer dashboard: keys, usage, decision history
- Usage metering and billing (per decision or per month)
- Sandbox environment with test data for integration
- Client libraries and integration guides
- Terms of service, data processing agreement and service level agreement
- Pricing page and onboarding flow

## Recommended first step

Run one pilot with a single lender before building Phases 4 and 5.
A pilot on real data shows which features lenders actually need, and a
named pilot partner is the strongest evidence for grant and investor
applications.
