
"""Extract numerical features from URLs without visiting websites."""

import ipaddress
import re
from urllib.parse import urlsplit

import numpy as np
from scipy.sparse import csr_matrix

from sklearn.base import BaseEstimator, TransformerMixin


# Suspicious terms are statistical signals, not proof of phishing.
SUSPICIOUS_KEYWORDS = (
    "login",
    "verify",
    "update",
    "secure",
    "account",
    "password",
    "banking",
    "wallet",
    "confirm",
    "signin",
    "support",
    "billing",
    "authentication",
)

SHORTENER_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "rebrand.ly",
    "shorturl.at",
}


FEATURE_NAMES = [
    "url_length",
    "hostname_length",
    "path_length",
    "query_length",
    "fragment_length",
    "hostname_dot_count",
    "hostname_label_count",
    "subdomain_label_count",
    "digit_count",
    "hostname_digit_count",
    "letter_count",
    "special_character_count",
    "hyphen_count",
    "underscore_count",
    "at_symbol_count",
    "question_mark_count",
    "equals_count",
    "ampersand_count",
    "percent_count",
    "slash_count",
    "path_segment_count",
    "query_parameter_count",
    "has_ip_address",
    "has_punycode",
    "has_port",
    "has_nonstandard_port",
    "has_query",
    "has_fragment",
    "encoded_character_count",
    "suspicious_keyword_count",
    "has_shortener_domain",
    "double_slash_in_path",
]


def clean_url_text(url: str) -> str:
    """
    Prepare a URL as text for the model.

    The "http://", "https://" and leading "www." parts are removed because
    our training datasets record them inconsistently (one source always
    uses https://, another never has a scheme). Keeping them would teach
    the model which dataset a URL came from instead of what phishing
    looks like.
    """
    text = str(url or "").strip().lower()

    if "://" in text:
        text = text.split("://", 1)[1]

    if text.startswith("www."):
        text = text[4:]

    return text


def extract_url_features(raw_url: str) -> dict:
    """
    Extract measurable URL characteristics.

    This function does not make a phishing decision.
    It only generates numerical features for the ML model.
    """

    url = str(raw_url or "").strip()
    lower_url = url.lower()

    candidate = url

    # Support domain values without an explicit scheme.
    if "://" not in candidate:
        candidate = "http://" + candidate

    try:
        parsed = urlsplit(candidate)

        hostname = (parsed.hostname or "").lower()
        path = parsed.path or ""
        query = parsed.query or ""
        fragment = parsed.fragment or ""

        try:
            port = parsed.port
        except ValueError:
            port = None

    except ValueError:
        hostname = ""
        path = ""
        query = ""
        fragment = ""
        port = None

    labels = [
        label for label in hostname.split(".") if label
    ]

    try:
        ipaddress.ip_address(hostname)
        has_ip = 1
    except ValueError:
        has_ip = 0

    # This is a simple hostname-label heuristic, not a
    # public-suffix-list-based registrable-domain calculation.
    subdomain_count = (
        max(0, len(labels) - 2) if not has_ip else 0
    )

    query_parameters = [
        item for item in query.split("&") if item
    ]

    encoded_count = len(
        re.findall(r"%[0-9a-fA-F]{2}", url)
    )

    keyword_count = sum(
        keyword in lower_url
        for keyword in SUSPICIOUS_KEYWORDS
    )

    is_shortener = int(
        any(
            hostname == domain
            or hostname.endswith("." + domain)
            for domain in SHORTENER_DOMAINS
        )
    )

    try:
        nonstandard_port = int(
            port is not None and port not in (80, 443)
        )
    except TypeError:
        nonstandard_port = 0

    features = {
        "url_length": len(url),
        "hostname_length": len(hostname),
        "path_length": len(path),
        "query_length": len(query),
        "fragment_length": len(fragment),
        "hostname_dot_count": hostname.count("."),
        "hostname_label_count": len(labels),
        "subdomain_label_count": subdomain_count,
        "digit_count": sum(char.isdigit() for char in url),
        "hostname_digit_count": sum(
            char.isdigit() for char in hostname
        ),
        "letter_count": sum(char.isalpha() for char in url),
        "special_character_count": sum(
            not char.isalnum() for char in url
        ),
        "hyphen_count": url.count("-"),
        "underscore_count": url.count("_"),
        "at_symbol_count": url.count("@"),
        "question_mark_count": url.count("?"),
        "equals_count": url.count("="),
        "ampersand_count": url.count("&"),
        "percent_count": url.count("%"),
        "slash_count": url.count("/"),
        "path_segment_count": len(
            [segment for segment in path.split("/") if segment]
        ),
        "query_parameter_count": len(query_parameters),
        "has_ip_address": has_ip,
        "has_punycode": int("xn--" in hostname),
        "has_port": int(port is not None),
        "has_nonstandard_port": nonstandard_port,
        "has_query": int(bool(query)),
        "has_fragment": int(bool(fragment)),
        "encoded_character_count": encoded_count,
        "suspicious_keyword_count": keyword_count,
        "has_shortener_domain": is_shortener,
        "double_slash_in_path": int("//" in path),
    }

    return features


class URLFeatureExtractor(BaseEstimator, TransformerMixin):
    """
    Scikit-learn compatible transformer for URL features.

    Accepts an iterable of URL strings and returns a sparse
    numerical feature matrix.
    """

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        rows = []

        for url in X:
            features = extract_url_features(clean_url_text(url))

            rows.append([
                features[name] for name in FEATURE_NAMES
            ])

        if not rows:
            return csr_matrix((0, len(FEATURE_NAMES)))

        return csr_matrix(
            np.asarray(rows, dtype=np.float64)
        )

    def get_feature_names_out(self, input_features=None):
        return np.asarray(FEATURE_NAMES, dtype=object)
