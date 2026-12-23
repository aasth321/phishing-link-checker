# Day 3 – Chrome Extension Integration and URL Verification

## Project: Phishing Link Protector

### Overview

On Day 3, a Chrome browser extension was integrated with the Phishing Link Protector backend. The extension checks website URLs and helps users identify potentially harmful or phishing websites while browsing.

The extension communicates with the FastAPI backend, which analyzes the URL and returns a prediction indicating whether the website is legitimate or phishing.

## Technologies Used

- Python
- FastAPI
- JavaScript
- HTML
- CSS
- Google Chrome Extensions (Manifest V3)
- Machine Learning

## Project Structure

```text
browser-extension/
│
├── manifest.json
├── background.js
├── content.js
├── popup.html
├── popup.css
├── popup.js
├── warning.html
├── warning.css
└── warning.js
```

## Backend URL Configuration

The Chrome extension communicates with the locally running FastAPI backend.

**Backend Base URL:**
```text
http://127.0.0.1:8000
```

**URL Detection API:**
```text
http://127.0.0.1:8000/api/v2/check
```

**API Documentation:**
```text
http://127.0.0.1:8000/docs
```

## How to Run the Backend

1. Open the project folder in VS Code.
2. Open the terminal.
3. Activate the virtual environment:

```powershell
.\.venv-check\Scripts\Activate.ps1
```

4. Start the FastAPI server:

```powershell
uvicorn app.main:app --reload
```

5. Open the following URL to verify that the backend is running:

```text
http://127.0.0.1:8000/docs
```

## How to Install the Extension in Chrome

1. Open Google Chrome.
2. Enter the following URL in the address bar:

```text
chrome://extensions/
```

3. Enable **Developer mode** in the top-right corner.
4. Click **Load unpacked**.
5. Select the `browser-extension` folder from the project.
6. The Phishing Link Protector extension will appear in the Chrome extensions list.
7. Pin the extension to the Chrome toolbar for easy access.

## How the Extension Works

The extension follows these steps:

1. **Website Detection:** When a user visits a website, the extension detects its URL.
2. **Background Processing:** The background script sends the URL to the FastAPI backend.
3. **API Communication:** The backend receives the URL through the `/api/v2/check` endpoint.
4. **URL Analysis:** The backend analyzes the URL using the project's detection logic and machine learning model.
5. **Prediction Response:** The backend returns the prediction, including the URL verdict and confidence information.
6. **Content Script:** The content script checks the prediction returned by the backend.
7. **Warning Display:** If the URL is classified as phishing, the extension displays a security warning page to alert the user.
8. **Legitimate Website:** If the URL is classified as legitimate, the user can continue browsing normally.

## How to Test the Extension

1. Start the FastAPI backend.
2. Make sure the Chrome extension is enabled.
3. Open Chrome and visit a website.
4. The extension checks the website URL through the backend.
5. If the URL is classified as phishing, a warning page is displayed.
6. If the URL is classified as legitimate, no phishing warning is displayed.

### Local Testing

Use the project's `test-links.html` file to test the extension with sample URLs.

Open the file in Chrome and click the test links.

**Note:** Detection results depend on the backend's classification logic and model. A legitimate URL may occasionally be incorrectly classified, so test results should not be treated as guaranteed.

## Important Notes

- The FastAPI backend must be running for URL verification to work.
- The extension uses the local backend address `http://127.0.0.1:8000`.
- The extension is currently configured for local development.
- For deployment, update the API URL in `background.js` to the deployed backend address.
- The extension should be reloaded from `chrome://extensions/` after making changes to its files.

## Day 3 Achievement

Successfully integrated the Chrome extension with the FastAPI backend.

The extension can:
- Detect website URLs while browsing.
- Send URLs to the backend for analysis.
- Receive phishing or legitimate predictions.
- Display a warning page for URLs classified as phishing.
- Help users identify potentially unsafe websites.

**Day 3 Status: Chrome Extension Integration Completed.**