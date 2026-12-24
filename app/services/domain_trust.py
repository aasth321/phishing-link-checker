"""
Popular-domain rule.

The project dataset contains the 20,000 most popular websites (Tranco
list). A URL whose site domain is on that list is treated as legitimate
without asking the ML model, which prevents false alarms on login pages
of big sites (e.g. accounts.google.com).

Free hosting platforms are handled carefully: on github.io, netlify.app,
blogspot.com, pages.dev and similar, every user gets their own subdomain.
The Public Suffix List "private" section tells us about these, so
"evil.netlify.app" counts as its own site and is NOT trusted just because
netlify.app is popular. The retraining script also removes any popular
domain where our phishing data shows phishing pages (see
scripts/retrain_model.py), and the hosts below are never trusted.
"""

import tldextract

from app.core.config import TRUSTED_DOMAINS_PATH

# Google services where anyone can publish pages or forms.
NEVER_TRUSTED_HOSTS = {
    "sites.google.com",
    "forms.gle",
    "storage.googleapis.com",
    "firebasestorage.googleapis.com",
    "dl.dropboxusercontent.com",
}

# Offline Public Suffix List snapshot (no download), including the
# private section that lists hosting platforms such as netlify.app.
_extract = tldextract.TLDExtract(
    cache_dir=None,
    suffix_list_urls=(),
    include_psl_private_domains=True,
)


def get_site_domain(hostname: str) -> str:
    """
    Return the domain a site owner controls.

    mail.google.com    -> google.com
    shop.example.co.uk -> example.co.uk
    evil.netlify.app   -> evil.netlify.app
    """
    hostname = hostname.lower().strip(".")
    return _extract(hostname).top_domain_under_public_suffix or hostname


def load_trusted_domains() -> set[str]:
    """Read models/trusted_domains.txt (one domain per line)."""
    if not TRUSTED_DOMAINS_PATH.is_file():
        return set()

    lines = TRUSTED_DOMAINS_PATH.read_text(encoding="utf-8").splitlines()
    return {line.strip().lower() for line in lines if line.strip()}


def find_trusted_domain(hostname: str, trusted_domains: set[str]) -> str | None:
    """Return the matching popular domain, or None if not trusted."""
    if hostname in NEVER_TRUSTED_HOSTS:
        return None

    site_domain = get_site_domain(hostname)
    return site_domain if site_domain in trusted_domains else None
