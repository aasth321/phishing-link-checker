Phishing Link Protector
A Google Chrome extension that checks every website you open with a machine
learning model and shows a warning page before phishing sites. A FastAPI
backend does the analysis and a React dashboard is used to monitor and manage it.
Educational, defensive cybersecurity project (CEHPOINT internship).
A "legitimate" result means "no phishing signs found", not a guarantee.

1. How the parts work together
 You open a website in Chrome
            │
            ▼
 ┌──────────────────────────┐   POST /api/check   ┌───────────────────────────┐
 │ Chrome extension          │ ──────────────────▶ │ FastAPI backend (port 8000)│
 │ browser-extension/        │ ◀────────────────── │ app/                       │
 │ • watches navigations     │   verdict + reasons │ 1. blocklist               │
 │ • shows warning page      │                     │ 2. allowlist               │
 │ • popup: status, checks   │                     │ 3. popular-domain rule     │
 └──────────────────────────┘                     │ 4. ML model (models/)      │
                                                   │ saves every check ───┐     │
 ┌──────────────────────────┐   GET /api/stats    └──────────────────────┼─────┘
 │ React dashboard (5173)    │ ──────────────────▶   SQLite database ◀───┘
 │ admin-console/            │   lists, history     phishing_protector.db
 └──────────────────────────┘   (needs API key)
1. You open a page. The extension sees it through Chrome's webNavigation events.
2. It sends the URL to POST /api/check. The backend analyses the URL as text
   and never visits the website.
3. Legitimate: nothing happens and the page opens normally (badge OK).
   Phishing: the tab is replaced by the extension's warning page (badge !).
   Backend unreachable: the page opens normally (badge ?). A connection
   problem is never reported as phishing.
4. The warning page offers Go back to safety or, after ticking a confirmation
   box, Continue to the website for the rest of the browser session.
5. Every check is saved in SQLite. The dashboard reads it through the API.
2. Requirements
Tool	Version	Used for
Python	3.12 (3.13 also tested)	Backend, model, tests
Node.js	22 LTS (or 20.19+)	Dashboard, extension tests
Google Chrome	any recent version	Extension
VS Code	optional	Editing, running, debugging
3. Run it on Windows (VS Code + PowerShell)
Open the phishing-link-protector folder in VS Code (File → Open Folder),
then open terminals with Terminal → New Terminal.
Terminal 1: backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
On the first start the backend creates a .env file with a random
admin API key (used to sign in to the dashboard). To display only the
admin key line, run:
Get-Content .env | Select-String '^ADMIN_API_KEY='
Keep this key private. Do not share it in screenshots, upload it to GitHub,
or include your .env file in the submission ZIP.

Check that it works: open http://127.0.0.1:8000/docs (Swagger) and
http://127.0.0.1:8000/health ("status": "healthy").
Terminal 2: dashboard
cd admin-console
npm.cmd install
npm.cmd run dev
Open http://localhost:5173 and log in with the ADMIN_API_KEY from .env.
Chrome extension
1. Open chrome://extensions/.
2. Turn on Developer mode (top right).
3. Click Load unpacked and select the browser-extension folder.
4. Pin the extension (puzzle icon → pin) and click it: the popup should say
   Backend online.
5. Drag test-links.html into a Chrome tab and click the links to try it.
VS Code shortcut: the Run and Debug panel has ready-made launch
configurations: Backend: FastAPI (debug), Dashboard: npm run dev,
Backend + Dashboard, Tests: pytest (all) and Model: retrain.
Select the .venv interpreter when VS Code asks.

4. Project structure
phishing-link-protector/
├── app/                         FastAPI backend
│   ├── main.py                  Creates the app, middleware, startup (loads model)
│   ├── api/
│   │   ├── check_routes.py      GET /health, POST /api/check (public)
│   │   ├── list_routes.py       Allowlist/blocklist endpoints (API key)
│   │   ├── admin_routes.py      Statistics and history for the dashboard (API key)
│   │   └── schemas.py           Request/response formats and validation
│   ├── core/
│   │   ├── config.py            Settings from .env
│   │   └── security.py          API key check, rate limiting, size limit, headers
│   ├── services/
│   │   ├── check_service.py     Decision order (lists → popular domain → model) + saving
│   │   └── domain_trust.py      Popular-domain rule
│   ├── ml/
│   │   ├── url_features.py      32 numeric URL features + URL text cleaning
│   │   ├── pipeline.py          TF-IDF + features + Logistic Regression
│   │   ├── predict.py           Loads the model, predicts with the threshold
│   │   ├── explain.py           "Why" explanations from feature weights
│   │   ├── prediction_cache.py  Remembers recent predictions (5 min)
│   │   ├── domain_split.py      Train/test split that keeps each domain on one side
│   │   └── evaluate.py          Accuracy, precision, recall, F1, confusion matrix
│   ├── data/
│   │   ├── preprocessing.py     URL validation and normalization
│   │   ├── dataset_builder.py   Combines collected URLs (Day 1)
│   │   └── collectors/          OpenPhish, PhishTank, Tranco downloaders (Day 1)
│   └── database/
│       ├── connection.py        SQLAlchemy engine and sessions
│       ├── models.py            Tables: urls, verdicts, lists, model_versions
│       └── init_db.py           Creates tables at startup
├── browser-extension/           Chrome extension (Manifest V3)
│   ├── manifest.json            Permissions and files
│   ├── background.js            Automatic checking, cache, badge, redirects
│   ├── popup.html/.css/.js      Toolbar popup
│   ├── warning.html/.css/.js    Phishing warning page
│   └── icons/
├── admin-console/               React + Vite dashboard
│   └── src/  api.js, App.jsx, components.jsx, pages/*.jsx
├── models/
│   ├── phishing_model.joblib    Trained model
│   ├── model_info.json          Version, date and test results
│   └── trusted_domains.txt      Popular domains for the popular-domain rule
├── datasets/
│   ├── processed/urls.csv                   Your collected data (Tranco + OpenPhish)
│   └── external/public_urls_sample.csv.gz   Public benign/malicious URL sample
├── reports/                     Model evaluation results
├── scripts/
│   ├── retrain_model.py         Retrain and evaluate the model
│   ├── collect_data.py          Download fresh data (Day 1 collector)
│   └── package_project.py       Build a clean ZIP
├── tests/                       pytest tests + tests/extension (Node tests)
├── days/                        Daily internship notes (historical: they describe each earlier version)
├── test-links.html              Demo page with safe test links
├── .vscode/                     VS Code settings and launch configurations
├── Dockerfile, docker-compose.yml, .dockerignore
├── requirements.txt, .env.example, .gitignore
├── README.md                    This file
└── DEMO_GUIDE.md                Script and Q&A for the internship demo
5. How detection works
The backend applies four steps in order. The first one that matches decides.
Step	Rule	Result
1	URL or domain is on the blocklist	phishing
2	URL or domain is on the allowlist	legitimate
3	Domain is one of the ~20,000 most popular sites (Tranco list)	legitimate
4	Otherwise the ML model gives a phishing probability. At 0.8 or above it is phishing	phishing / legitimate
List entries. A domain such as example.com covers the whole site and all
subdomains. A full URL with a path (https://example.com/login) covers only that page.

Popular-domain rule. URL-only models often misjudge real sign-in pages
(accounts.google.com, login.microsoftonline.com) because they contain words
like login and account. Popular sites are therefore not sent to the model.
Free hosting platforms are handled carefully:
- Sites on platforms such as netlify.app, github.io, pages.dev and
  blogspot.com count as separate sites (Public Suffix List, private section).
  evil.netlify.app is not trusted just because netlify.app is popular.
- Any popular domain where the OpenPhish data shows phishing (for example
  weebly.com, gitbook.io, godaddysites.com) is removed from the list
  automatically during retraining.
- sites.google.com, forms.gle and Google/Dropbox file-hosting addresses are never trusted.
You can switch the rule off with TRUST_POPULAR_DOMAINS=false in .env.
The ML model
- Input: the URL text only. Nothing is downloaded.
- Features:
  1. Character 3-to-5-grams weighted with TF-IDF (log, ogin, verif, ...).
  2. 32 measured values: length, dots, subdomains, digits, hyphens, @, IP address,
     punycode, suspicious words, URL shortener, query parameters, and so on.
- Classifier: Logistic Regression. It is linear, so each verdict can be
  explained by listing the features with the largest contributions
  (shown on the warning page and in the dashboard).
- http://, https:// and www. are removed before analysis, because the
  training sources record them inconsistently. Keeping them would teach the
  model which dataset a URL came from instead of what phishing looks like.
Results
Measured on a test set of 21,626 URLs from domains the model never saw during
training (domain-aware split, so no domain appears in both sets):
Metric (threshold 0.8)	Value
Accuracy	93.5%
Precision (warnings that were right)	97.8%
Recall (malicious URLs caught)	76.6%
F1 score	85.9%
False alarms on legitimate URLs	0.6% (98 of 15,999)
At threshold 0.5 recall rises to 91.0%, but false alarms rise to 6.4%. We chose
0.8 because a tool that blocks normal websites too often gets switched off.
Full details are in reports/model_evaluation.json.
Known limitations (important for the evaluation)
- New phishing on fresh domains is the weak spot. Only 2 of the 21 recent
  OpenPhish URLs in the test set were caught. Examples: compromised real sites
  (customhousebaptist.org.uk/sbb/) and bare new domains (papehket.top/).
  These look like normal small websites when only the URL is analysed. There are
  only 300 recent phishing examples, and the larger public dataset is older.
  Mitigations: the blocklist, collecting fresh data and retraining.
- Tranco domains are popular, not verified safe. A hacked popular site would be trusted.
- The extension redirects as soon as the verdict arrives (usually a few
  milliseconds with a local backend). A page may start loading for that short time.
Why the model was retrained (what changed from Day 2)
The Day 2 model scored 99.9% accuracy but flagged almost every real page as
phishing (Google search, GitHub, Wikipedia and YouTube all scored 1.0). In
datasets/processed/urls.csv all 20,000 legitimate rows are bare homepages
(https://sectigo.com/) while all 300 phishing rows have paths, so the model
learned "has a path = phishing". The new training data adds 60,000 real
legitimate URLs with paths plus 30,000 malicious URLs from a public research
dataset. The scores above are lower but honest, and the model now works for
real browsing.
6. API
Interactive documentation: http://127.0.0.1:8000/docs. Click Authorize and
paste the API key to try the admin endpoints.
Method	Endpoint	Key?	Purpose
GET	/health	no	API, database and model status
POST	/api/check	no	"Check a URL: {""url"": ""..."", ""client"": ""extension""}"
GET	/api/auth/verify	yes	Dashboard login check
GET	/api/stats	yes	Totals, 7-day chart, recent activity, model info
GET	/api/history	yes	History. Filters: search, verdict, decision_source, client, limit, offset
GET	/api/lists	yes	List entries (?list_type=allow or block)
POST	/api/lists	yes	"Add {""value"": ""example.com"", ""list_type"": ""block"", ""reason"": ""...""}"
DELETE	/api/lists/{id}	yes	Remove an entry
Example POST /api/check answer (shortened):
{
  "verdict": "phishing",
  "decision_source": "model",
  "phishing_probability": 1.0,
  "threshold": 0.8,
  "reasons": ["Model: words such as login, verify, account (value: 2) pointed towards phishing."],
  "top_features": [{"description": "words such as login, verify, account (value: 2)", "contribution": 5.61}]
}
For list and popular-domain decisions phishing_probability is null. No score is invented.
7. Security
Protection	Where
API key for all admin endpoints (X-API-Key header, constant-time comparison)	app/core/security.py
No default password: a random key is generated into .env	app/core/config.py
Key is never in frontend code: typed at login, kept in sessionStorage	admin-console/src/api.js
Extension needs no key for normal use. The optional admin key is typed in the popup and stored only in the browser	popup.js
Rate limiting: 120 checks / 60 admin requests per minute per IP	security.py
Input validation: http/https only, valid hostnames, max 4,096 characters, no control characters	preprocessing.py, schemas.py
Request size limit: bodies over 10 KB → 413, chunked bodies → 411	SecurityMiddleware
SSRF protection by design: the backend never opens submitted URLs (a test proves no network connection is made)	test_check_never_opens_network_connections
Timeouts: the extension gives up after 5 s; collectors use request timeouts	background.js, collectors/
"Safe errors: unexpected errors return ""Internal server error"" without details"	main.py
CORS: only the dashboard address is allowed	ALLOWED_ORIGINS
Security headers: nosniff, X-Frame-Options: DENY, no-referrer	SecurityMiddleware
Minimal extension permissions: webNavigation, storage, activeTab, and host access only to the backend	manifest.json
"Warning page is not web-accessible, uses textContent only, and ""continue"" requests are accepted only from it"	warning.js, background.js
Passwords inside URLs (user:pass@host) are dropped before saving	preprocessing.py
Privacy note: the database stores the URLs you visit while the extension is on.
It stays on your computer. Turn protection off in the popup when you don't want this.
8. Database
SQLite file phishing_protector.db in the project folder (created automatically).
Table	Contents
urls	Each unique URL checked (original, normalized, hostname, first seen)
verdicts	One row per check: verdict, decision source, probability, model version, client, time
lists	Allowlist and blocklist entries (value, domain/url, reason)
model_versions	Test results of each trained model
The extension, the dashboard and the API all use this one database through the backend.
Delete the file to start with an empty history.
9. Tests
# Python: backend, ML, database, security (72 tests)
python -m pytest -v

# Extension logic + extension/backend communication (9 tests, needs Node.js)
node --test tests/extension/background.test.mjs
Test file	Covers
tests/test_preprocessing.py	URL validation, normalization, feature extraction
tests/test_model.py	Model loading, legitimate URLs, synthetic phishing-like URLs, explanations, cache, popular-domain rule, domain split, training
tests/test_api.py	Health, checks, invalid input, size limits, CORS, SSRF, rate limiting, 503 without model, API key on every admin endpoint, allow/blocklist behaviour, history filters, statistics
tests/extension/background.test.mjs	URL filtering, warning redirect, backend failure is not phishing, cache, continue-anyway (no loop), toggle, real backend round trip (skipped if the backend is off)
Python tests use a temporary database and a test key, so your data and .env
are not touched. The phishing-like test URLs are made up and never visited.
10. Retraining the model
python -m scripts.retrain_model
It loads both datasets, normalizes and de-duplicates the URLs, splits them by
domain, trains, evaluates, and saves models/phishing_model.joblib,
models/model_info.json, models/trusted_domains.txt and reports/.
It takes about 1–2 minutes. Restart the backend afterwards.

To add fresh phishing data first, run python -m scripts.collect_data. It downloads
the current OpenPhish feed (plus PhishTank if PHISHTANK_APP_KEY is set in .env)
and the Tranco list into datasets/processed/urls.csv, replacing the old file.
Then retrain.
11. Docker
Copy-Item .env.example .env      # then set ADMIN_API_KEY in .env
docker compose up --build
- Backend + Swagger: http://127.0.0.1:8000/docs
- Dashboard: http://localhost:5173
- The database is kept in the Docker volume backend-data.
The extension is loaded into Chrome the same way as before.
12. Packaging
Project ZIP (no .venv, node_modules, caches, database or .env):
python -m scripts.package_project      # creates dist\phishing-link-protector.zip
Extension:
- For a demo, Load unpacked is enough.
- To share it as one file: chrome://extensions → Pack extension → select
  browser-extension. Chrome creates a .crx file and a .pem key. Keep the
  .pem private; it is needed to publish updates.
- For the Chrome Web Store, ZIP the contents of browser-extension.
- For a backend on another server, change API_BASE in background.js and
  host_permissions in manifest.json, then reload the extension.
13. Troubleshooting
Problem	Fix
Activate.ps1 cannot be loaded because running scripts is disabled	For the current terminal session, run Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass, then activate again.
uvicorn is not recognized	Activate the venv first (.\.venv\Scripts\Activate.ps1) or use python -m uvicorn app.main:app --reload
ModuleNotFoundError: No module named 'app'	Run commands from the project folder (the one containing app/), not from app/
"/health shows ""model_loaded"": false"	models/phishing_model.joblib is missing or the scikit-learn version differs. Run pip install -r requirements.txt, or retrain
Popup says Backend offline	Start the backend on port 8000. The extension only talks to 127.0.0.1:8000 / localhost:8000
"Dashboard: ""Cannot reach the backend"""	Backend not running, or the dashboard is not on port 5173 (CORS allows only 5173)
Dashboard login fails	Copy ADMIN_API_KEY from .env exactly; restart the backend after changing .env
Port 5173 is already in use	Close the other npm.cmd run dev window
Extension changes have no effect	Click the reload icon on the extension in chrome://extensions
A list change is not applied in Chrome yet	The extension remembers results for 2 minutes; wait or restart Chrome
A real site is wrongly blocked	Use Continue to the website, or add the domain to the allowlist in the dashboard
14. Datasets and credits
- datasets/processed/urls.csv: collected on Day 1. 300 phishing URLs from
  OpenPhish and 20,000 popular domains from the
  Tranco list (see reports/data_collection_summary.json).
- datasets/external/public_urls_sample.csv.gz: a random sample (60,000 benign,
  30,000 malicious, seed 42) of the public labelled URL dataset from
  faizann24/Using-machine-learning-to-detect-malicious-URLs
  (data/data.csv). Labels: 0 benign, 1 malicious. This data is older than
  the OpenPhish data and its "malicious" class also contains malware and spam URLs.
- Public Suffix List snapshot via the tldextract package.