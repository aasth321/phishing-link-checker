
# Day 2 – Model and Explanations

## Objective
Improve the Day 1 phishing URL classifier and add understandable explanations, allow/block list overrides and prediction caching.

## 1. Feature Engineering

Implemented 34 numerical URL features, including:

- URL and hostname length
- Number of subdomains and dots
- Digits and special characters
- URL parameters
- HTTPS indicator
- IP address detection
- Punycode detection
- Suspicious keyword indicators
- URL shortener detection

Combined engineered features with character-level TF-IDF.

## 2. Improved Machine Learning Model

Developed a Day 2 classifier using:

- Character-level TF-IDF
- Engineered numerical URL features
- FeatureUnion
- StandardScaler
- Logistic Regression

Implemented domain-aware stratified train/test splitting.

Compared the Day 1 baseline and Day 2 model using the same training and testing partitions.

### Model Artifacts

- `models/phishing_model_day2.joblib`
- `reports/day2_model_comparison.json`
- `reports/day2_confusion_matrix.csv`

### Evaluation Metrics

- Accuracy
- Precision
- Recall
- F1-score
- Confusion matrix

Actual results are recorded in the model comparison report.

## 3. Model Explainability

Implemented feature-contribution explanations using Logistic Regression coefficients.

The explanation engine provides:

- Features supporting phishing classification
- Features supporting legitimate classification
- Feature contribution values
- Plain-English explanations
- Phishing probability
- Decision score

Contributions are calculated from the fitted model and transformed feature values.

## 4. Allow and Block List Overrides

Implemented the following endpoints:

- `POST /api/v2/lists`
- `GET /api/v2/lists`
- `DELETE /api/v2/lists/{entry_id}`
- `POST /api/v2/check`

Decision priority:

1. Block list
2. Allow list
3. Machine learning model

Block-list decisions take priority when a URL appears in both lists.

Every successful prediction is recorded in SQLite.

List matching uses exact normalized URLs.

## 5. Prediction Caching

Implemented a thread-safe in-memory cache.

Configuration:

- Cache expiration: 300 seconds
- Maximum capacity: 1,000 entries
- Cache key: normalized URL and model version
- LRU eviction
- Cache hit and miss statistics
- Model-version invalidation

Allow/block lists are checked before cached model results.

Policy overrides are not cached as ML predictions.

Statistics endpoint:

`GET /api/v2/cache/stats`

## 6. Automated Testing

Day 2 tests cover:

- URL feature extraction
- Domain-aware splitting
- Model explainability
- Feature contribution reconstruction
- Allow/block overrides
- Conflicting list priorities
- Prediction caching
- Cache expiration
- Cache invalidation
- API integration

Total reported project test result: 53 passed.

## 7. Running Day 2

Install dependencies:

```powershell
python -m pip install -r requirements-lock.txt
```

Train the improved model:

```powershell
python -m scripts.train_day2
```

Run tests:

```powershell
python -m pytest -v
```

Start the API:

```powershell
python -m uvicorn app.main:app --reload
```

Open Swagger:

`http://127.0.0.1:8000/docs`

## 8. Day 2 Completion Status

Feature engineering: Completed

Improved model: Completed

Model explanations: Completed

Allow/block overrides: Completed

Prediction caching: Completed

Automated tests: 53 passed

**Status: Day 2 implementation completed and verified.**

## 9. Known Limitations

- Cache is in-memory and is cleared when the application restarts.
- Cache is local to each application process.
- Allow/block matching currently uses exact normalized URLs.
- Administrative authentication is not yet implemented.
- Model explanations are model associations, not causal proof.
- Tranco-derived benign labels remain provisional.
