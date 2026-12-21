# Phishing Link Checker

### Intelligent Phishing URL Detection and Analysis System

A machine-learning-based phishing detection system designed to identify potentially malicious URLs and help users make safer decisions before visiting suspicious websites.

The project combines URL feature extraction, machine learning, explainable predictions, allow/block list management, prediction caching, and a REST API built with FastAPI.

**Project Repository:** https://github.com/aasth321/phishing-link-checker

---

## Project Overview

Phishing attacks often use deceptive URLs to trick users into visiting fraudulent websites and sharing sensitive information.

The aim of this project is to develop a practical phishing link checker that analyses submitted URLs and predicts whether they are potentially legitimate or phishing-related.

The system uses machine learning to analyse URL patterns and characteristics without opening or visiting the submitted website.

The project is being developed in stages, with the goal of extending the detection service into a complete application with a browser extension and an administrative interface.

## Objectives

- Detect potentially malicious and phishing URLs using machine learning.
- Collect and preprocess URL datasets for model training.
- Extract meaningful lexical and structural features from URLs.
- Compare a baseline model with an enhanced feature-based model.
- Provide understandable explanations for model predictions.
- Maintain allow and block lists for known URLs.
- Store URL submissions and prediction history.
- Improve response performance using caching.
- Develop a browser extension and administrative interface in later stages.
- Build a reliable, testable and installable application.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| Backend Framework | FastAPI |
| Machine Learning | Scikit-learn |
| Text Feature Extraction | TF-IDF |
| Classification Algorithm | Logistic Regression |
| Data Processing | Pandas, NumPy |
| Database | SQLite |
| ORM | SQLAlchemy |
| Model Storage | Joblib |
| API Documentation | Swagger / OpenAPI |
| Testing | Pytest |
| Version Control | Git and GitHub |

## Project Architecture

```text
phishing-link-checker/
│
├── app/
│   ├── main.py
│   │
│   ├── api/
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   ├── day2_routes.py
│   │   └── day2_schemas.py
│   │
│   ├── core/
│   │   └── config.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── init_db.py
│   │
│   ├── data/
│   │   ├── preprocessing.py
│   │   ├── dataset_builder.py
│   │   └── collectors/
│   │
│   ├── ml/
│   │   ├── features.py
│   │   ├── url_features.py
│   │   ├── domain_split.py
│   │   ├── train.py
│   │   ├── train_day2.py
│   │   ├── predict.py
│   │   ├── predict_day2.py
│   │   ├── explain.py
│   │   ├── evaluate.py
│   │   └── prediction_cache.py
│   │
│   └── services/
│       ├── prediction_service.py
│       └── day2_prediction_service.py
│
├── datasets/
│   ├── raw/
│   └── processed/
│
├── models/
│
├── reports/
│
├── scripts/
│
├── tests/
│
├── days/
│   ├── day-1-data-and-baseline/
│   │   └── README.md
│   │
│   └── day-2-model-and-explanations/
│       └── README.md
│
├── requirements.txt
├── requirements-lock.txt
├── .gitignore
└── README.md
```

*Note: This represents the intended shared project structure. Some folders and files may be added as development progresses.*

## Implemented Features

### Day 1 – Dataset Collection and Baseline Model

- Collected phishing URL data from available phishing feeds.
- Used legitimate-domain candidates to support dataset preparation.
- Cleaned and preprocessed URL data.
- Created a processed dataset for model training.
- Set up an SQLite database for storing URLs and prediction records.
- Developed a baseline machine learning pipeline using character-level TF-IDF and Logistic Regression.
- Evaluated the trained model and generated evaluation reports.
- Integrated the model with FastAPI.
- Implemented the initial URL-checking endpoint.
- Tested the API and database integration.

### Day 2 – Enhanced Detection and Explainability

- Developed 34 URL-based lexical and structural features.
- Created an enhanced machine learning pipeline combining TF-IDF and numerical URL features.
- Implemented domain-aware train/test splitting to reduce domain leakage.
- Compared the baseline and enhanced models using the same evaluation split.
- Implemented feature-level explanations using Logistic Regression coefficients.
- Added allow-list and block-list functionality.
- Implemented policy-based overrides before machine learning prediction.
- Added an in-memory TTL/LRU prediction cache.
- Added cache statistics and cache-related tests.

### Planned Development

The following stages are part of the project roadmap and should be updated when their implementations are complete.

- Browser extension for checking links and displaying phishing warnings.
- Administrative dashboard for viewing URL verdicts and reports.
- Detection history and model performance visualisation.
- Additional security improvements and deployment preparation.
- Final integration, documentation and demonstration.

## How the Detection System Works

```text
           User submits a URL
                   |
                   v
          URL normalization
                   |
                   v
          Check Block List
                   |
          +--------+--------+
          |                 |
        Blocked          Not blocked
          |                 |
          v                 v
    Phishing verdict    Check Allow List
                            |
                     +------+------+
                     |             |
                   Allowed     Not allowed
                     |             |
                     v             v
              Legitimate      Check cache
              policy result       |
                                  v
                         ML prediction
                                  |
                                  v
                         Feature explanation
                                  |
                                  v
                         Return API response
```

The allow-list and block-list decisions are policy overrides. They are not machine learning predictions.

## Machine Learning Approach

### Baseline Model

The baseline model uses:

- Character-level TF-IDF vectorization.
- Logistic Regression classification.
- Processed URL data.
- Model evaluation and confusion matrix generation.

### Enhanced Day 2 Model

The enhanced model combines textual and numerical URL information.

**Textual features:**
- Character patterns in URLs.
- TF-IDF representation.

**Numerical features:**
- URL length.
- Hostname length.
- Number of dots and subdomains.
- Number of digits.
- Special character counts.
- Presence of an IP address.
- HTTPS indicator.
- Punycode indicator.
- Suspicious keywords.
- URL shortener indicators.
- Query and path characteristics.

The model also generates feature contributions to help explain why a URL received a particular prediction.

**Important:** A machine learning prediction is an indication of risk, not a guarantee that a website is safe or malicious.

## API Endpoints

### Day 1 API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Checks backend health |
| POST | `/api/v1/check` | Checks a submitted URL using the baseline model |

### Day 2 API

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v2/check` | Checks a URL using the enhanced detection service |
| POST | `/api/v2/lists` | Adds an allow-list or block-list entry |
| GET | `/api/v2/lists` | Retrieves list entries |
| DELETE | `/api/v2/lists/{entry_id}` | Deletes a list entry |
| GET | `/api/v2/cache/stats` | Displays prediction cache statistics |

### API Documentation

After starting the FastAPI application, open:

```text
http://127.0.0.1:8000/docs
```

This provides interactive Swagger documentation for the available API endpoints.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/aasth321/phishing-link-checker.git
cd phishing-link-checker
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

If using the pinned dependency file:

```bash
python -m pip install -r requirements-lock.txt
```

### 4. Start the Application

```bash
uvicorn app.main:app --reload
```

### 5. Open API Documentation

Visit:

```text
http://127.0.0.1:8000/docs
```

## Example API Request

**Endpoint:**

```text
POST /api/v2/check
```

Example request:

```json
{
  "url": "https://example.com"
}
```

The response contains the prediction information and, for machine learning results, the relevant probability and feature explanation fields.

The exact response schema is available in the Swagger documentation.

## Dataset Sources

The project uses publicly available sources for phishing URL collection and domain information.

- PhishTank – phishing URL information.
- OpenPhish – phishing URL feed.
- Tranco – domain ranking information used to identify legitimate-domain candidates.

Tranco-listed domains are treated as legitimate candidates for dataset construction, not as independently verified safe websites.

## Testing

Testing is performed using Pytest.

Reported development test results:

- Day 1: 14 tests passed.
- Day 2: 53 tests passed in the latest reported full test run.
- Explainability contribution reconstruction tested.
- Allow-list and block-list override behaviour tested.
- Cache hits, bypass behaviour and expiration tested.
- Application route registration verified.

Run the test suite:

```bash
python -m pytest -v
```

Actual model evaluation results should be taken from the generated reports rather than estimated or assumed.

## Model Evaluation

Evaluation reports are generated during model training.

Relevant report files include:

```text
reports/
├── model_evaluation.json
├── confusion_matrix.csv
├── day2_model_comparison.json
└── day2_confusion_matrix.csv
```

Evaluation can include:

- Accuracy
- Precision
- Recall
- F1-score
- Confusion matrix
- Baseline versus enhanced model comparison

## Security and Limitations

- Submitted URLs are analysed as strings; the detection pipeline does not need to visit the submitted website.
- A predicted legitimate result does not guarantee that a website is safe.
- Allow-list and block-list entries can override machine learning predictions.
- Phishing feeds and domain rankings may contain outdated or incomplete information.
- Dataset labels can contain noise.
- Model performance depends on dataset quality and distribution.
- Sensitive configuration and user data should not be committed to the public repository.

## Future Improvements

- Browser extension integration.
- Real-time phishing warnings.
- Administrative dashboard.
- Improved model evaluation and monitoring.
- More robust dataset validation.
- Additional URL and domain intelligence.
- Deployment and production configuration.
- Improved user experience and reporting.

## Project Status

| Development Stage | Status |
|---|---|
| Day 1 – Dataset and Baseline Model | Implemented |
| Day 2 – Enhanced Model and Explainability | Implemented according to reported tests |
| Day 3 – Browser Extension and Admin Console | Planned / pending |
| Day 4 – Security, Testing and Packaging | Planned / pending |
| Day 5 – Final Integration and Delivery | Planned / pending |

## Author

Developed as a machine learning and cybersecurity project focused on phishing URL detection, explainable predictions and practical application development.

**Repository:** https://github.com/aasth321/phishing-link-checker

---

*This project is intended for educational and defensive cybersecurity purposes.*