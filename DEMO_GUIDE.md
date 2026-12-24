# Demo guide: Phishing Link Protector

A short script for presenting the project, plus answers to questions an
evaluator is likely to ask. Start the backend and dashboard and load the
extension before the demo (see README section 3).

---

## The project in one minute

> "Phishing Link Protector is a Chrome extension that protects users while they
> browse. Every time a website is opened, the extension sends its URL to my
> FastAPI backend. The backend checks an allowlist and blocklist, then a list of
> popular domains, and otherwise asks a machine learning model trained on about
> 108,000 URLs. If the URL is classified as phishing, the extension replaces the
> page with a warning before the user can type a password. Every check is saved
> in a SQLite database, and a React dashboard shows the statistics and lets an
> administrator manage the lists."

Four parts:

| Part | Technology | Job |
|---|---|---|
| Chrome extension | JavaScript, Manifest V3 | Watches navigation, shows warnings, popup |
| Backend | Python, FastAPI | Validates URLs, applies rules, runs the model, saves results |
| ML model | scikit-learn (TF-IDF + Logistic Regression) | Phishing probability for a URL |
| Dashboard | React + Vite | Statistics, history, allow/blocklist management |

---

## Demo script (about 8 minutes)

1. **Swagger** (<http://127.0.0.1:8000/docs>): show `POST /api/check` and try
   `http://paypal-secure-login.verify-account.test/signin`. Point out `verdict`,
   `phishing_probability`, `reasons` and `decision_source`.
2. **Normal browsing**: open `https://en.wikipedia.org/wiki/Phishing`. It opens
   normally and the badge shows **OK**. Open the popup and show "Looks legitimate".
3. **Phishing**: open `test-links.html` and click a phishing-like link. The warning
   page appears. Explain the probability, the threshold, and the "Why" list.
4. **Go back to safety**, then show **Continue to the website** (checkbox required)
   and explain that it lasts only for this browser session.
5. **Dashboard** (<http://localhost:5173>): log in with the key. Show the Overview
   (your checks appear live) and History with search and filters.
6. **Blocklist**: add `example.org`, then open `https://example.org/`. It is blocked,
   and the warning says "Administrator blocklist".
7. **Check URL page**: show the feature contributions table for a phishing-like URL.
8. **Reliability**: stop the backend and open any site. The page opens normally
   with a grey **?** badge. *"A connection problem is never treated as phishing."*
9. **Tests**: run `python -m pytest` (72 passed) and
   `node --test tests/extension/background.test.mjs` (9 passed).

---

## Likely questions and answers

**Why does the model only look at the URL, not the page content?**
It is fast (milliseconds), works before the page loads, and the server never has
to visit dangerous sites. That also removes the risk of SSRF (being tricked into
connecting to internal systems). The trade-off: phishing on hacked legitimate
sites is hard to spot from the URL alone.

**What are TF-IDF character n-grams?**
The URL is cut into overlapping groups of 3–5 characters (`log`, `ogi`, `gin`,
`login`). TF-IDF gives each group a weight: high if it appears in this URL but is
rare across all URLs. That lets the model learn patterns such as `verif`, `-secure`
or `.php` without a hand-written word list.

**Why Logistic Regression and not a neural network?**
It trains in about a minute, is accurate enough on URL text, and is
**explainable**. Each feature's weight × value shows exactly how much it pushed
toward phishing, and that is what the warning page shows.

**How did you test fairly?**
With a *domain-aware split*: all URLs of a domain are either in training or in
testing, never both. Otherwise the model could memorise domains, and the test
score would look better than real-world performance.

**Your Day 2 model had 99.9% accuracy. Why is it now 93.5%?**
The old score was misleading. In the old dataset every legitimate URL was a bare
homepage and every phishing URL had a path, so the model learned "path = phishing"
and flagged Google search, GitHub and YouTube pages. The test set had the same
pattern, so the mistake was invisible. I found it by testing real browsing URLs,
added a public dataset of real legitimate URLs with paths, and retrained. A lower
but honest score is more useful than a high misleading one.

**Why a threshold of 0.8 instead of 0.5?**
Choosing the threshold is a trade-off. At 0.5 the model catches 91% of malicious
URLs but wrongly warns on 6.4% of legitimate ones. At 0.8 it catches 77% with
only 0.6% false alarms (precision 97.8%). Users switch off tools that block normal
websites, so I preferred fewer false alarms. It is configurable in `.env`.

**What is the popular-domain rule and isn't it risky?**
The top ~20,000 sites (Tranco list) skip the model, because URL-only models
misjudge real sign-in pages such as `accounts.google.com`. To avoid trusting
phishing on free hosting, sites like `x.netlify.app` count as separate sites (Public
Suffix List), and popular domains where my phishing data shows phishing (such as
`weebly.com`) are removed automatically. The remaining risk is a hacked popular
site; the blocklist covers that.

**What are the weaknesses?**
New phishing on fresh, plain-looking domains: only 2 of 21 recent OpenPhish
test URLs were caught. I have only 300 recent phishing examples, and the larger
public dataset is older. The fix is more fresh data (`scripts/collect_data.py`)
and retraining. Adding page-content features would be the next step.

**How is the backend secured?**
API key on admin endpoints (constant-time comparison, no default key), rate
limiting, input validation, request size limit, CORS limited to the dashboard,
generic error messages, security headers, and the server never opens submitted
URLs. The key is never in the extension or dashboard source code; it is typed in
at login.

**How does the extension avoid infinite redirect loops?**
The warning page is a `chrome-extension://` page, which is never checked. "Continue"
adds the site to a session list that is skipped. A guard also prevents redirecting
the same tab twice for the same URL within one second.

**Why no content script?**
Chrome's `webNavigation` API already reports every navigation, including link
clicks, typed URLs and redirects. A content script would need permission to read
every website. Fewer permissions means a safer extension.
