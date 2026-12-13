<div align="center">

# 🚀 OpenFraudLabs Explainable Credit Decision Intelligence Platform

> **End-to-end Explainable AI platform for Credit Risk Decision Intelligence powered by Machine Learning, SHAP, and MLOps.**
<!-- Social Links -->

<p>
  <a href="https://www.openfraudlabs.com">
    <img src="https://img.shields.io/badge/Website-OpenFraudLabs-blue?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Website"/>
  </a>

  <a href="https://github.com/odugbile1993">
    <img src="https://img.shields.io/badge/GitHub-Ayodele Odugbile-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub"/>
  </a>

  <a href="https://www.linkedin.com/in/ayodele-odugbile-939b97185/">
    <img src="https://img.shields.io/badge/LinkedIn-Connect-0077B5?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn"/>
  </a>

  <a href="https://scholar.google.com/citations?user=xQu8Qf0AAAAJ&hl=en&authuser=1">
    <img src="https://img.shields.io/badge/Google-Scholar-4285F4?style=for-the-badge&logo=googlescholar&logoColor=white" alt="Google Scholar"/>
  </a>
</p>

<!-- Technology Badges -->

<p>
  <img src="https://img.shields.io/badge/Python-3.11%20to%203.13-blue" />
  <img src="https://img.shields.io/badge/scikit--learn-ML-orange" />
  <img src="https://img.shields.io/badge/CatBoost-Supported-green" />
  <img src="https://img.shields.io/badge/Gradient%20Boosting-Champion-success" />
  <img src="https://img.shields.io/badge/Explainability-SHAP-red" />
  <img src="https://img.shields.io/badge/API-FastAPI-black" />
  <img src="https://img.shields.io/badge/Status-Prototype-yellow" />
</p>

</div>

---

## 📖 Overview

OpenFraudLabs Credit Decision Intelligence Platform is an end-to-end Machine Learning system designed to support smarter credit decisions through explainable AI, business rule automation, and risk analytics.

Unlike traditional credit scoring systems that focus solely on prediction, this platform combines:

- Machine Learning
- Explainable AI (SHAP)
- Business Rules
- Decision Intelligence
- Model Benchmarking
- Threshold Optimization
- Feature Engineering

to provide transparent, business-driven lending recommendations.

The project is being developed as the foundation of the OpenFraudLabs AI platform. The goal is an enterprise-grade credit decision API that lenders can integrate and pay for by usage. See the [Enterprise Roadmap](docs/enterprise_roadmap.md) for the path from this prototype to that product.

# ⚡ Quick Start (Prototype v0.6.0)

The platform now runs end to end as a working prototype: a REST API and an interactive demo app on top of the decision engine.

![Explainable Credit Decision Demo](docs/images/demo.png)

## 1. Install

Requires **Python 3.11, 3.12 or 3.13**. Check with `python3 --version`. Newer versions (3.14+) may not have ready-made packages for the pinned libraries yet.

```bash
git clone https://github.com/Odugbile1993/credit-risk-mlops.git
cd credit-risk-mlops
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

## 2. Run the demo app

```bash
streamlit run app/streamlit_app.py
```

Enter a borrower's details and get the probability of default, risk band, policy alerts, SHAP explanations and a lending recommendation.

## 3. Run the API

```bash
uvicorn app.api:app --reload
```

Interactive docs: http://localhost:8000/docs

| Endpoint | Method | API key | What it does |
|---|---|---|---|
| `/health` | GET | No | Liveness check |
| `/v1/model-info` | GET | Yes | Model type, decision threshold and risk bands |
| `/v1/evaluate` | POST | Yes | Full decision report for one borrower |
| `/v1/evaluate/batch` | POST | Yes | Decision reports for up to 100 borrowers |

### API keys

Set keys as `client_name:key` pairs before starting the server:

```bash
export CREDIT_API_KEYS="demo:$(python3 -c "import secrets; print('sk_' + secrets.token_urlsafe(32))")"
export CREDIT_API_REQUIRE_KEY=1
uvicorn app.api:app
```

Callers send their key in the `X-API-Key` header. If `CREDIT_API_KEYS` is not set, the API runs in open development mode with no key check. See `.env.example` for all settings.

### Rate limits

Each client may make 60 requests per minute by default (`CREDIT_API_RATE_LIMIT`). A batch counts one request per borrower. Over the limit, the API returns `429` with a `Retry-After` header.

### Example request

```bash
curl -X POST http://localhost:8000/v1/evaluate \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_KEY" \
  -d '{
    "revolving_utilization": 0.95,
    "age": 45,
    "past_due_30_59": 2,
    "debt_ratio": 0.6,
    "monthly_income": 3000,
    "open_credit_lines": 8,
    "times_90_days_late": 1,
    "real_estate_loans": 1,
    "past_due_60_89": 1,
    "dependents": 1
  }'
```

Example response (shortened):

```json
{
  "recommendation": "Manual Review",
  "approved": false,
  "prediction": {
    "prediction": 1,
    "probability": 0.5094,
    "risk_band": "High Risk"
  },
  "alerts": [],
  "explanations": [
    {
      "feature": "90-Day Late Payments",
      "contribution": 1.2315,
      "direction": "Increase Risk",
      "description": "Repeated serious delinquencies significantly increased the predicted default risk."
    }
  ],
  "request_id": "0b6c1c1e-5a53-4f0e-9a50-3f1b0c0f8a11",
  "api_version": "v0.6.0"
}
```

Every response carries an `X-Request-ID` header. Send your own `X-Request-ID` to trace a call end to end.

### Errors

All errors share one format:

```json
{
  "error": {
    "code": "rate_limited",
    "message": "Rate limit exceeded: 60 requests per minute",
    "request_id": "0b6c1c1e-5a53-4f0e-9a50-3f1b0c0f8a11"
  }
}
```

| Status | Code | Meaning |
|---|---|---|
| 401 | `unauthorized` | Missing or invalid API key |
| 422 | `invalid_request` | A field is missing or out of range |
| 429 | `rate_limited` | Too many requests this minute |
| 500 | `internal_error` | The decision could not be produced |

## 4. Run with Docker

```bash
docker build -t credit-decision-api .
docker run -p 8000:8000 credit-decision-api
```

## 5. Run the tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

> This is a prototype built on a public dataset. It is not intended for real lending decisions.

## Troubleshooting

| Problem | Fix |
|---|---|
| `command not found: python` | On macOS and Linux use `python3`. |
| `Failed to build scikit-learn` or errors about `gfortran` | Your Python is too new. Install Python 3.12 (`brew install python@3.12` on macOS) and create the environment with `python3.12 -m venv venv`. |
| `Read timed out` or `Failed to resolve pypi.org` | The connection dropped. Run `pip install --default-timeout=120 --retries 10 -r requirements.txt` again. |
| Streamlit asks for an email on first run | Press Enter to skip. |
| `command not found: streamlit` | The install did not finish, or the environment is not active. Run `source venv/bin/activate`. |

# ✨ Current Capabilities

## 🤖 Machine Learning

- Gradient Boosting Model
- Random Forest
- Logistic Regression
- CatBoost
- Model Registry
- Model Benchmarking

---

## 🧠 Explainable AI

- SHAP Explanations
- Human-readable predictions
- Feature contribution analysis

---

## 📈 Business Intelligence

- Credit Risk Bands
- Decision Engine
- Policy Alerts
- Threshold Optimization
- Manual Review Recommendation

---

## ⚙️ MLOps

- REST API (FastAPI)
- Interactive Demo App (Streamlit)
- Docker Image
- Continuous Integration (GitHub Actions)
- Input Validation
- Modular Architecture
- Reusable Components
- Configuration Management
- Testing Framework
- Production-ready Project Structure

---

## 📊 Feature Engineering

- Income per Dependent
- Estimated Monthly Debt
- Disposable Income
- Delinquency Score
- Utilization Band
- Age Band

# 💼 Business Impact

This platform focuses on improving lending decisions rather than simply improving model accuracy.

Recent experimentation demonstrated that:

- Recall improved from **20.32% → 51.36%**
- High-risk borrower detection increased by **153%**
- Achieved without retraining the underlying model
- Implemented using Threshold Optimization
  
This demonstrates how decision policy optimization can generate significant business value while reducing potential loan losses.

# 🏗️ System Architecture

```text
                        +----------------------+
                        |   Borrower Input     |
                        +----------+-----------+
                                   |
                                   v
                    +----------------------------+
                    | Feature Engineering Layer  |
                    +-------------+--------------+
                                  |
                                  v
                     +---------------------------+
                     | Machine Learning Model    |
                     | (Gradient Boosting)       |
                     +-------------+-------------+
                                   |
                                   v
                    +----------------------------+
                    | Prediction Service         |
                    +-------------+--------------+
                                  |
                    +-------------+--------------+
                    |                            |
                    v                            v
        +----------------------+      +----------------------+
        | Business Rule Engine |      | SHAP Explainability  |
        +----------+-----------+      +----------+-----------+
                   |                             |
                   +-------------+---------------+
                                 |
                                 v
                   +-----------------------------+
                   | Decision Intelligence Layer |
                   +-------------+---------------+
                                 |
                                 v
                     +--------------------------+
                     | Final Lending Decision   |
                     | Approve                 |
                     | Manual Review           |
                     | Reject                  |
                     +--------------------------+

```

# 📂 Project Structure

```text
credit-risk-mlops/
│
├── app/
│   ├── api.py                  # FastAPI service
│   ├── security.py             # API key authentication
│   ├── rate_limit.py           # Per-client rate limiting
│   └── streamlit_app.py        # Interactive demo app
│
├── data/
│   ├── raw/
│   └── processed/
│
├── docs/
│
├── models/
│   └── credit_risk_gradient_boosting_model.pkl
│
├── notebooks/
│
├── src/
│   ├── benchmark.py
│   ├── benchmark_runner.py
│   ├── business_rules.py
│   ├── config.py
│   ├── decision_engine.py
│   ├── evaluation_service.py
│   ├── explainability/
│   │   └── explainer.py
│   ├── feature_engineering.py
│   ├── feature_mapper.py
│   ├── metrics.py
│   ├── model_loader.py
│   ├── model_registry.py
│   ├── predictor.py
│   ├── schemas.py
│   ├── threshold_optimizer.py
│   ├── train.py
│   └── validation.py
│
├── tests/
│
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
│
└── README.md
```

# 📈 Current Model Performance

## Champion Model

| Metric | Value |
|---------|------:|
| Model | Gradient Boosting |
| ROC-AUC | **86.64%** |
| Precision | **38.64%** |
| Recall | **51.36%*** |

> *Recall achieved after Threshold Optimization using a 0.20 decision threshold.*

---

### Benchmark Results

| Model | Recall | ROC-AUC |
|---------|------:|------:|
| Logistic Regression | 4.15% | 70.68% |
| Random Forest | 19.18% | 84.07% |
| Gradient Boosting | **20.32%** | **86.64%** |
| CatBoost | 19.71% | 86.40% |

```

🚀 Core Features

✅ Machine Learning Credit Risk Prediction

✅ Explainable AI using SHAP

✅ Business Rule Engine

✅ Decision Intelligence Layer

✅ Human-readable Explanations

✅ Model Benchmarking

✅ Threshold Optimization

✅ Feature Engineering

✅ Policy Alerts

✅ Risk Band Classification

✅ Evaluation Service

✅ Modular MLOps Architecture

✅ Production-ready Codebase
```

# 🏢 Road to an Enterprise API

The target is a hosted credit decision API that lenders integrate and pay for by usage. The full plan is in [docs/enterprise_roadmap.md](docs/enterprise_roadmap.md). In short:

| Phase | Goal | Key work |
|---|---|---|
| 1. Secure hosted API | A pilot partner can call it safely | API keys, rate limits, HTTPS hosting, versioned and batch endpoints |
| 2. Defensible decisions | Every decision can be reproduced and explained | Decision log, model versioning, calibration, fairness report |
| 3. Fit to each customer | It works on the customer's own portfolio | Training on customer data, per-customer rules and thresholds |
| 4. Reliable operations | It can be trusted in production | Monitoring, drift alerts, retraining, security and data protection |
| 5. Commercial launch | A customer can sign up and pay | Dashboard, usage billing, sandbox, SLA and legal terms |

# 🗺️ Development Roadmap

## ✅ Version 1.0: Core Platform (Completed)

- [x] Credit Risk Prediction Engine
- [x] Gradient Boosting Model
- [x] Model Registry
- [x] Model Benchmarking Framework
- [x] Feature Engineering Pipeline
- [x] SHAP Explainability
- [x] Business Rule Engine
- [x] Decision Intelligence Layer
- [x] Threshold Optimization
- [x] Evaluation Service
- [x] Modular Project Architecture
- [x] Comprehensive Unit Tests

---

## 🚧 Version 1.1: Model Improvement (In Progress)

- [ ] Hyperparameter Optimization
- [ ] Cross-Validation Pipeline
- [ ] Feature Selection
- [ ] Probability Calibration
- [ ] Cost-sensitive Learning
- [ ] Business Cost Simulation
- [ ] Automated Model Comparison Report

---

## 🚀 Version 2.0: Production MLOps (In Progress)

- [x] FastAPI REST API
- [x] Docker Support
- [x] CI Pipeline (GitHub Actions)
- [ ] Continuous Deployment
- [ ] Model Versioning
- [ ] MLflow Integration
- [ ] Model Monitoring
- [ ] Logging & Observability
- [ ] Configuration Profiles
- [ ] Automated Retraining Pipeline

---

## 🌐 Version 3.0: OpenFraudLabs Platform

- [x] Interactive Streamlit Demo App
- [ ] Loan Portfolio Risk Dashboard
- [x] Real-time Credit Decision API (prototype)
- [ ] Explainable AI Dashboard
- [ ] User Authentication
- [ ] Admin Console
- [ ] Multi-model Deployment
- [ ] Cloud Deployment
- [ ] Public Documentation Portal

---

## 🔬 Long-Term Research

- [ ] Explainable AI Benchmarking
- [ ] Fairness & Bias Evaluation
- [ ] Drift Detection
- [ ] Graph-based Fraud Detection
- [ ] Generative AI Decision Assistant
- [ ] Large Language Model Integration
```
 📸 Example Workflow

Borrower Information

```
Age: 45
Monthly Income: $5,000
Debt Ratio: 0.42
Credit Utilization: 0.87
30–59 Day Late Payments: 2
Dependents: 3
```

↓

Feature Engineering

```
Income per Dependent
Estimated Monthly Debt
Disposable Income
Delinquency Score
Utilization Band
Age Band
```

↓

Machine Learning Prediction

```
Default Probability: 24%
```

↓

Business Rules

```
✓ Medium Risk

✓ Manual Review Required
```

↓

Explainable AI

```
Top Risk Drivers

• High Credit Utilization

• Previous Late Payments

• High Debt Burden
```

↓

Final Recommendation
```

Manual Review
```


 🤝 Contributing

Contributions are welcome.

Whether you're interested in:

- Machine Learning
- Credit Risk Analytics
- MLOps
- Explainable AI
- Python Development
- Testing
- Documentation

feel free to open an issue or submit a pull request.

OpenFraudLabs aims to become a collaborative space for building practical AI systems that solve real business problems.
```
# 👨‍💻 About the Author

## Ayodele Odugbile

**Machine Learning Engineer | AI Researcher | Founder, OpenFraudLabs**

I build explainable AI systems and decision intelligence solutions focused on **Credit Risk, Fraud Detection, Explainable AI (XAI), MLOps, and Trustworthy AI**. My work bridges the gap between machine learning research and production-ready systems that deliver measurable business value.

As the founder of **OpenFraudLabs**, I'm building open, practical AI solutions for decision intelligence, AI data operations, and trustworthy machine learning. The long-term vision is to develop production-grade AI products while contributing research and open-source tools that advance responsible AI.

---
## 🌐 Connect with Me

<p align="left">
  <a href="https://www.openfraudlabs.com" target="_blank">
    <img src="https://img.shields.io/badge/OpenFraudLabs-Website-blue?style=for-the-badge&logo=googlechrome&logoColor=white" alt="Website"/>
  </a>

  <a href="https://github.com/odugbile1993" target="_blank">
    <img src="https://img.shields.io/badge/GitHub-Ayodele-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub"/>
  </a>

  <a href="https://www.linkedin.com/in/ayodele-odugbile-939b97185/" target="_blank">
    <img src="https://img.shields.io/badge/LinkedIn-Ayodele_Odugbile-0077B5?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn"/>
  </a>

  <a href="https://scholar.google.com/citations?user=xQu8Qf0AAAAJ&hl=en&authuser=1" target="_blank">
    <img src="https://img.shields.io/badge/Google-Scholar-4285F4?style=for-the-badge&logo=googlescholar&logoColor=white" alt="Google Scholar"/>
  </a>
</p>


