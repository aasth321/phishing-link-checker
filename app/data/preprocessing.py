"""URL validation and normalization utilities."""

import re
from urllib.parse import urlsplit, urlunsplit

MAX_URL_LENGTH = 4096
HOSTNAME_PATTERN = re.compile(r"^[a-z0-9_.-]+$")


def normalize_url(raw_url: str) -> str | None:
    """
    Turn a URL into one standard form, or return None if it is invalid.

    - Only http and https are accepted.
    - The scheme and hostname are lowercased.
    - Default ports (80, 443) and the #fragment are removed.
    - A missing path becomes "/".
    - "user@host" tricks are kept (they are a phishing signal), but any
      password in the URL is dropped so it is never stored.
    """
    if not isinstance(raw_url, str):
        return None

    value = raw_url.strip()

    if not value or len(value) > MAX_URL_LENGTH:
        return None

    # Reject control characters such as newlines.
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        return None

    # Some feeds contain a domain without an explicit scheme.
    if "://" not in value:
        value = "http://" + value

    try:
        parts = urlsplit(value)
        scheme = parts.scheme.lower()

        if scheme not in {"http", "https"} or not parts.hostname:
            return None

        port = parts.port  # raises ValueError for an invalid port

        hostname = parts.hostname.encode("idna").decode("ascii").lower()
        hostname = hostname.rstrip(".")

        if not hostname:
            return None

        # A hostname may only contain letters, digits, dots and hyphens and
        # needs a dot (example.com) unless it is localhost or an IPv6 address.
        if ":" not in hostname and (
            not HOSTNAME_PATTERN.match(hostname)
            or ("." not in hostname and hostname != "localhost")
        ):
            return None

        if ":" in hostname:  # IPv6 address
            hostname = f"[{hostname}]"

        netloc = hostname

        if port is not None and not (
            (scheme == "http" and port == 80)
            or (scheme == "https" and port == 443)
        ):
            netloc += f":{port}"

        if parts.username:
            netloc = f"{parts.username}@{netloc}"

        return urlunsplit((scheme, netloc, parts.path or "/", parts.query, ""))

    except (ValueError, UnicodeError):
        return None


def is_valid_http_url(raw_url: str) -> bool:
    """Return True when the input is a valid HTTP or HTTPS URL."""
    return normalize_url(raw_url) is not None


def get_hostname(normalized_url: str) -> str:
    """Return the lowercase hostname of a normalized URL."""
    return (urlsplit(normalized_url).hostname or "").lower()
