
"""URL validation and normalization utilities."""

from urllib.parse import urlsplit, urlunsplit


def normalize_url(raw_url: str) -> str | None:
    """
    Normalize an HTTP or HTTPS URL for consistent storage.

    The original URL should be retained separately.
    Fragments are removed because they are not sent to the server.
    """
    if not isinstance(raw_url, str):
        return None

    value = raw_url.strip()

    if not value or len(value) > 4096:
        return None

    if any(ord(char) < 32 for char in value):
        return None

    # Some feeds contain a domain without an explicit scheme.
    if "://" not in value:
        value = "http://" + value

    try:
        parts = urlsplit(value)
        scheme = parts.scheme.lower()

        if scheme not in {"http", "https"}:
            return None

        if not parts.hostname:
            return None

        # Do not accept URLs containing embedded credentials.
        if parts.username is not None or parts.password is not None:
            return None

        port = parts.port

        hostname = parts.hostname.encode("idna").decode("ascii").lower()
        hostname = hostname.rstrip(".")

        if not hostname:
            return None

        if ":" in hostname and not hostname.startswith("["):
            hostname = f"[{hostname}]"

        netloc = hostname

        # Remove default ports only.
        if port is not None:
            if not (
                (scheme == "http" and port == 80)
                or (scheme == "https" and port == 443)
            ):
                netloc += f":{port}"

        path = parts.path or "/"

        normalized = urlunsplit(
            (
                scheme,
                netloc,
                path,
                parts.query,
                "",
            )
        )

        return normalized

    except (ValueError, UnicodeError):
        return None


def is_valid_http_url(raw_url: str) -> bool:
    """Return True when the input is a valid HTTP or HTTPS URL."""
    return normalize_url(raw_url) is not None
