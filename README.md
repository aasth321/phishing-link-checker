<<<<<<< HEAD
# Phishing Link Checker

A machine-learning-based phishing URL classification service built with Python, Scikit-learn, SQLite and FastAPI.

## 1. Project Overview

Phishing websites often use misleading URLs to trick users into visiting fraudulent websites. This project uses machine learning to classify submitted URLs as phishing or legitimate candidates.

The application collects publicly available URL data, processes it, trains a baseline classification model and provides predictions through a REST API.

This is the Day 1 implementation of the Cephoint Phishing Link Checker project.

## 2. Day 1 Features

- Phishing URL collection from PhishTank.
- Phishing URL collection from OpenPhish.
- Legitimate-domain candidate collection from Tranco.
- URL normalization and duplicate removal.
- Dataset generation in CSV format.
- SQLite database with five tables.
- Character-level TF-IDF feature extraction.
- Logistic Regression classification.
- Model evaluation using a held-out test set.
- Model serialization using Joblib.
- FastAPI REST API for URL classification.
- Prediction history stored in SQLite.
- Automated tests using Pytest.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Programming language |
| FastAPI | Backend API |
| Uvicorn | API server |
| Scikit-learn | Machine learning |
| Pandas | Dataset processing |
| NumPy | Numerical operations |
| SQLAlchemy | Database operations |
| SQLite | Data storage |
| Joblib | Model serialization |
| Pydantic | Request validation |
| Pytest | Automated testing |
| HTTPX2 | FastAPI test client compatibility |

## 4. Project Structure

```text
phishing-link-checker/
│
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── routes.py
│   │   └── schemas.py
│   ├── core/
│   │   └── config.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── init_db.py
│   ├── data/
│   │   ├── collectors/
│   │   ├── preprocessing.py
│   │   └── dataset_builder.py
│   ├── ml/
│   │   ├── features.py
│   │   ├── train.py
│   │   ├── predict.py
│   │   └── evaluate.py
│   └── services/
│       └── prediction_service.py
│
├── datasets/
│   └── processed/
├── models/
├── reports/
├── scripts/
├── tests/
│
├── requirements.txt
├── requirements-lock.txt
├── .env.example
├── .gitignore
└── README.md
```

## 5. Prerequisites

- Windows 10 or Windows 11.
- Python 3.12.
- Visual Studio Code.
- PowerShell or Command Prompt.
- Internet access for public dataset collection.

Python download: https://www.python.org/downloads/

## 6. Installation on Windows

### Step 1: Open the project folder

Open the project directory in Visual Studio Code.

Open Terminal → New Terminal.

### Step 2: Create a virtual environment

```powershell
py -3.12 -m venv venv
```

### Step 3: Activate the environment

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate the environment again.

### Step 4: Upgrade pip

```powershell
python -m pip install --upgrade pip
```

### Step 5: Install dependencies

Install the tested package versions:

```powershell
python -m pip install -r requirements-lock.txt
```

Alternatively, install the direct project dependencies:

```powershell
python -m pip install -r requirements.txt
```

## 7. Environment Configuration

Create a local `.env` file by copying the example:

```powershell
Copy-Item .env.example .env
```

Example configuration:

```text
PROJECT_NAME=Phishing Link Checker
DATABASE_URL=sqlite:///./phishing_checker.db
MODEL_PATH=models/phishing_model.joblib
MODEL_VERSION=baseline-v1
PHISHTANK_APP_KEY=
```

The PhishTank application key is optional, although unauthenticated feed downloads may be limited.

Do not commit private keys or the `.env` file.

## 8. Database Initialization

Initialize the SQLite database:

```powershell
python -m app.database.init_db
```

The application creates five tables:

1. URLs
2. Verdicts
3. Lists
4. Reports
5. Model Versions

The database file is:

```text
phishing_checker.db
```

## 9. Data Collection

The application uses three public data sources.

### PhishTank

https://phishtank.org/

Provides publicly available phishing URL records.

### OpenPhish

https://openphish.com/

Provides phishing intelligence feeds.

### Tranco

https://tranco-list.eu/

Provides popular domain rankings used as provisional legitimate examples.

Run the collection script:

```powershell
python -m scripts.collect_data
```

The script attempts to collect up to 20,000 records per source.

It validates the URLs, removes duplicates, assigns labels and generates a combined dataset.

Output files:

```text
datasets/processed/urls.csv
reports/data_collection_summary.json
```

### Local CSV fallback

When a public feed is unavailable, local CSV files can be supplied.

Each CSV must contain a column named `url`.

Example:

```powershell
python -m scripts.collect_data --phishing-csv datasets/raw/phishing.csv --legitimate-csv datasets/raw/legitimate.csv
```

Record the source and provenance of any manually supplied dataset.

## 10. Dataset Import

Import the processed dataset into SQLite:

```powershell
python -m scripts.import_dataset
```

The importer:

- Validates URL records.
- Stores original and normalized URLs.
- Preserves source information.
- Stores classification labels.
- Skips duplicate records.
- Reports import statistics.

Label convention:

- 1 = Phishing
- 0 = Legitimate candidate

## 11. Machine Learning Model

The baseline classification model uses:

- Character-level TF-IDF.
- Logistic Regression.
- Stratified 80:20 train/test split.
- Random state 42.
- Balanced class weights.

Train the model:

```powershell
python -m app.ml.train
```

The trained model is saved using Joblib:

```text
models/phishing_model.joblib
```

Evaluation reports:

```text
reports/model_evaluation.json
reports/confusion_matrix.csv
```

The model is evaluated using:

- Accuracy.
- Precision.
- Recall.
- F1-score.
- Confusion matrix.

Metrics are calculated from actual held-out test predictions.

The training script also registers model information in the Model Versions database table.

## 12. Independent Model Prediction

Load the saved model without retraining:

```powershell
python -c "from app.ml.predict import load_model, predict_url; model=load_model(); print(predict_url('https://example.com', model))"
```

The output includes the submitted URL, normalized URL, classification verdict, confidence, phishing probability and model version.

## 13. Starting the FastAPI Application

Start the server:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Local API address:

http://127.0.0.1:8000

Keep the server terminal open while testing.

### Interactive API documentation

http://127.0.0.1:8000/docs

### Health endpoint

```http
GET /health
```

Returns:

- API status.
- Database connectivity.
- Model loading status.
- Current model version.

### URL classification endpoint

```http
POST /api/v1/check
```

Example request:

```json
{
  "url": "https://example.com"
}
```

The response contains the classification verdict, confidence, phishing probability, model version and basic prediction notes.

Successful predictions are recorded in the Verdicts database table.

The API does not visit or fetch submitted URLs.

## 14. Automated Testing

Run all automated tests:

```powershell
python -m pytest -v
```

The tests cover:

- URL validation and normalization.
- Dataset cleaning and duplicate removal.
- Label handling.
- Database insertion and relationships.
- Prediction history.
- Model loading and prediction.
- API health.
- URL-check endpoint.
- Invalid request handling.

Database and API tests use a temporary in-memory SQLite database.

## 15. Database Inspection

The database can be inspected through the SQLite Viewer extension in VS Code.

Open:

```text
phishing_checker.db
```

The tables are:

- urls
- verdicts
- lists
- reports
- model_versions

## 16. Data Quality and Limitations

- PhishTank and OpenPhish feeds may be unavailable or rate-limited.
- Tranco provides popular domains, not independently verified safe URLs.
- Tranco-derived labels are provisional legitimate candidates.
- URL-level deduplication does not prevent different URLs from the same domain appearing in both training and testing.
- Model predictions do not guarantee that a website is safe or malicious.
- Advanced feature-contribution explanations are not part of Day 1.
- Browser extensions and administration dashboards are not included in Day 1.

## 17. Security and Responsible Use

- The API does not automatically visit submitted URLs.
- Private configuration values must remain in `.env`.
- Public datasets must be accessed according to their usage policies.
- Classification results should be treated as a decision-support signal, not a definitive security guarantee.

## 18. Future Development

The project architecture is prepared for future additions:

- Advanced model explanations.
- Allow/block list overrides.
- Caching.
- Browser extension.
- Browser warning page.
- Admin console.
- Prediction history interface.
- Staff reports.
- Model metrics and version interface.
- Deployment packaging and additional security tests.

These features are outside the current Day 1 scope.

## 19. Complete Execution Sequence

The following sequence represents the full Day 1 setup on a fresh computer:

```powershell
# Create the virtual environment
py -3.12 -m venv venv

# Activate it
.\venv\Scripts\Activate.ps1

# Install dependencies
python -m pip install -r requirements-lock.txt

# Configure the environment
Copy-Item .env.example .env

# Initialize the database
python -m app.database.init_db

# Collect URL datasets
python -m scripts.collect_data

# Import collected records
python -m scripts.import_dataset

# Train the baseline model
python -m app.ml.train

# Run automated tests
python -m pytest -v

# Start FastAPI
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 20. Project Objective

The objective of Day 1 is to establish a working foundation for the Phishing Link Checker through public data collection, structured database storage, baseline machine learning and a functional REST API.

The project is designed to be extended during the subsequent development stages.

**Project:** Phishing Link Checker

**Development stage:** Day 1 – Data and Baseline

**Backend:** FastAPI

**Machine Learning:** Scikit-learn

**Database:** SQLite
=======
# phishing-link-checker
.
>>>>>>> df0820c7d6519dd9555e043c81b5449c7b0d6665
