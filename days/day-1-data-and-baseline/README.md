# Day 1 – Dataset Collection and Baseline Phishing Detection Model

## Overview

Day 1 focused on establishing the foundation of the Phishing Link Checker project.

The main objective was to collect and prepare URL data, create an SQLite database, train a baseline machine learning model and connect the model to a FastAPI backend.

By the end of this stage, the application could accept a URL through an API and return a machine learning prediction.

## Objectives

- Collect phishing URL data from available sources.
- Prepare and preprocess URL datasets.
- Create a structured SQLite database.
- Develop a baseline machine learning model.
- Evaluate the model.
- Integrate the trained model with FastAPI.
- Test URL prediction and database functionality.

## Technologies Used

- Python 3.12
- FastAPI
- Scikit-learn
- Pandas
- NumPy
- SQLite
- SQLAlchemy
- Joblib
- Pytest
- Git and GitHub

## Project Structure

```text
app/
│
├── main.py
│
├── api/
│   ├── routes.py
│   └── schemas.py
│
├── core/
│   └── config.py
│
├── database/
│   ├── connection.py
│   ├── models.py
│   └── init_db.py
│
├── data/
│   ├── preprocessing.py
│   ├── dataset_builder.py
│   └── collectors/
│       ├── phishtank.py
│       ├── openphish.py
│       └── legitimate.py
│
├── ml/
│   ├── features.py
│   ├── train.py
│   ├── predict.py
│   └── evaluate.py
│
└── services/
    └── prediction_service.py

datasets/
├── raw/
└── processed/
    └── urls.csv

models/
└── phishing_model.joblib

reports/
├── model_evaluation.json
└── confusion_matrix.csv

scripts/
├── collect_data.py
└── import_dataset.py

tests/
```

## 1. Dataset Collection

The first task was collecting URL data for phishing detection.

The project used the following sources:

### PhishTank

PhishTank provides information about reported phishing websites and URLs.

It was used as a source of phishing URL examples.

### OpenPhish

OpenPhish provides phishing URL intelligence and feeds.

It was also used to collect phishing-related URL examples.

### Tranco

Tranco provides domain ranking information.

Its domains were used as legitimate-domain candidates for dataset preparation. Being listed in Tranco does not independently prove that a domain is safe.

## 2. Data Preprocessing

Raw URL data may contain duplicate entries, missing values and inconsistent formats.

Preprocessing was performed to prepare the data for machine learning.

The preprocessing process included:

- Cleaning URL records.
- Removing duplicate entries.
- Handling missing or invalid values.
- Normalizing URL data.
- Preparing phishing and legitimate candidate labels.
- Combining the collected data into a processed dataset.

The resulting dataset was stored at:

```text
datasets/processed/urls.csv
```

## 3. Database Design

An SQLite database was created to store URL information and prediction records.

Database file:

```text
phishing_checker.db
```

The database included the following tables:

| Table | Purpose |
|---|---|
| urls | Stores URL records |
| verdicts | Stores prediction results |
| lists | Stores allow-list and block-list entries |
| reports | Stores report information |
| model_versions | Stores registered model versions |

The `true_label` field was included in the URL records to support labelled dataset management.

Newly submitted URLs do not automatically receive a verified true label.

SQLAlchemy was used to interact with the database.

## 4. Baseline Machine Learning Model

A baseline phishing detection model was developed using:

**Character-level TF-IDF + Logistic Regression**

### Character-level TF-IDF

TF-IDF converts URL character patterns into numerical features.

Character-level analysis helps the model learn patterns such as:

- Suspicious URL structures.
- Unusual character combinations.
- Repeated symbols.
- Patterns frequently found in phishing URLs.

### Logistic Regression

Logistic Regression was used as the classification algorithm.

It learns from the prepared URL dataset and estimates the probability of a URL belonging to the phishing class.

The model produces a classification and associated probability information.

### Model Training

The training pipeline was implemented in:

```text
app/ml/train.py
```

The trained baseline model was saved as:

```text
models/phishing_model.joblib
```

## 5. Model Evaluation

The baseline model was evaluated using standard classification metrics.

These include:

### Accuracy

Measures the proportion of correctly classified samples.

### Precision

Measures how many URLs predicted as phishing were actually labelled phishing.

### Recall

Measures how many labelled phishing URLs were correctly identified.

### F1-score

Provides a combined measure of precision and recall.

### Confusion Matrix

Shows the relationship between actual and predicted classes.

The generated reports were saved in:

```text
reports/model_evaluation.json
reports/confusion_matrix.csv
```

Actual metric values should be read from these files.

## 6. FastAPI Backend Integration

The trained model was integrated into a FastAPI application.

The backend accepts a URL, processes it and returns the prediction.

### Available Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Checks whether the backend is running |
| POST | `/api/v1/check` | Checks a URL using the baseline model |

### Starting the Backend

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Run the FastAPI application:

```bash
uvicorn app.main:app --reload
```

Open the API documentation:

```text
http://127.0.0.1:8000/docs
```

## 7. Example URL Check

A URL such as:

```text
https://example.com
```

can be submitted through the URL-checking endpoint.

During development, this URL was tested successfully.

The model returned a legitimate prediction with:

- Model confidence: 98.12%
- Phishing probability: 1.88%

These values represent the model's prediction for that particular test. They do not establish that the website is guaranteed to be safe.

## 8. Testing and Verification

The following functionality was tested during Day 1:

- Backend startup.
- Health endpoint.
- URL-checking API.
- Model loading.
- Model prediction.
- Database record creation.
- Dataset import.
- Database table creation.
- Database integrity.
- Dependency installation in a clean virtual environment.

**Reported test result: 14 tests passed.**

The project dependencies were also installed in a separate clean environment to check reproducibility.

## 9. Important Files Created

| File | Purpose |
|---|---|
| `app/main.py` | FastAPI application entry point |
| `app/api/routes.py` | API endpoint definitions |
| `app/api/schemas.py` | Request and response schemas |
| `app/database/models.py` | Database models |
| `app/database/connection.py` | Database connection |
| `app/data/preprocessing.py` | Data cleaning and preprocessing |
| `app/data/dataset_builder.py` | Dataset preparation |
| `app/ml/features.py` | Baseline feature pipeline |
| `app/ml/train.py` | Model training |
| `app/ml/predict.py` | Prediction functionality |
| `app/ml/evaluate.py` | Model evaluation |
| `app/services/prediction_service.py` | Prediction service |
| `models/phishing_model.joblib` | Trained baseline model |
| `datasets/processed/urls.csv` | Processed dataset |

## 10. Challenges and Solutions

### Database Model Synchronization

A database import issue occurred because the SQLAlchemy URL model did not initially contain the `true_label` field.

**Solution:** The database model was updated to include the field, and the dataset import was tested again.

### Dependency Reproducibility

The project required a consistent Python environment.

**Solution:** A dependency list and locked dependency file were created, and installation was tested in a clean virtual environment.

### API and Model Integration

The trained model needed to be connected correctly to the FastAPI service.

**Solution:** The prediction service was integrated with the API route, and the URL-checking functionality was tested.

## 11. Day 1 Deliverables

- URL data collection scripts.
- Data preprocessing pipeline.
- Processed URL dataset.
- SQLite database and database models.
- Baseline TF-IDF and Logistic Regression model.
- Model evaluation reports.
- FastAPI backend.
- URL-checking endpoint.
- Automated tests.
- Project dependency files.
- Initial project documentation.

## 12. Day 1 Outcome

By completing Day 1, the project had a working foundation for phishing URL detection.

The system could collect and prepare URL data, train a baseline classification model, store relevant information in SQLite and expose URL predictions through a FastAPI endpoint.

This foundation was then extended during Day 2 with additional URL features, domain-aware model evaluation, explainable predictions, allow/block lists and caching.

---

**Project:** Phishing Link Checker

**Repository:** https://github.com/aasth321/phishing-link-checker

**Development Stage:** Day 1 – Completed according to reported implementation and tests.

*Developed for educational and defensive cybersecurity purposes.*