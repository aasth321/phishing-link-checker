
"""Explain Day 2 Logistic Regression predictions using feature contributions."""

from app.data.preprocessing import normalize_url
from app.ml.url_features import extract_url_features


NUMERIC_DESCRIPTIONS = {
    "url_length": "URL length",
    "hostname_length": "hostname length",
    "path_length": "URL path length",
    "query_length": "query length",
    "fragment_length": "fragment length",
    "hostname_dot_count": "number of dots in the hostname",
    "hostname_label_count": "number of hostname labels",
    "subdomain_label_count": "number of subdomains",
    "digit_count": "number of digits",
    "hostname_digit_count": "number of digits in the hostname",
    "letter_count": "number of letters",
    "special_character_count": "number of special characters",
    "hyphen_count": "number of hyphens",
    "underscore_count": "number of underscores",
    "at_symbol_count": "number of @ symbols",
    "question_mark_count": "number of question marks",
    "equals_count": "number of equals signs",
    "ampersand_count": "number of ampersands",
    "percent_count": "number of percent signs",
    "slash_count": "number of slashes",
    "path_segment_count": "number of path segments",
    "query_parameter_count": "number of query parameters",
    "uses_https": "HTTPS indicator",
    "has_ip_address": "IP-address indicator",
    "has_punycode": "punycode indicator",
    "has_port": "port indicator",
    "has_nonstandard_port": "nonstandard port indicator",
    "has_www_prefix": "www prefix indicator",
    "has_query": "query-string indicator",
    "has_fragment": "fragment indicator",
    "encoded_character_count": "number of encoded characters",
    "suspicious_keyword_count": "number of selected suspicious keywords",
    "has_shortener_domain": "URL-shortener indicator",
    "double_slash_in_path": "double-slash-in-path indicator",
}


def describe_feature(feature_name: str, values: dict) -> str:
    """Convert a model feature into a readable description."""

    if feature_name.startswith("url_numeric__"):
        name = feature_name.split("__")[-1]
        description = NUMERIC_DESCRIPTIONS.get(name, name)
        value = values.get(name)

        return f"{description} (observed value: {value})"

    if feature_name.startswith("char_tfidf__"):
        pattern = feature_name[len("char_tfidf__"):]

        return f"URL character pattern '{pattern}'"

    return f"Model feature '{feature_name}'"


def explain_prediction(
    url: str,
    model,
    top_n: int = 5,
) -> dict:
    """
    Calculate actual additive Logistic Regression contributions.

    Positive contributions push the phishing log-odds upward.
    Negative contributions push the phishing log-odds downward.
    """

    if top_n < 1:
        raise ValueError("top_n must be at least 1.")

    normalized_url = normalize_url(url)

    if normalized_url is None:
        raise ValueError("Invalid HTTP or HTTPS URL.")

    if "features" not in model.named_steps:
        raise ValueError("The supplied model is not a Day 2 pipeline.")

    feature_union = model.named_steps["features"]
    classifier = model.named_steps["classifier"]

    classes = list(classifier.classes_)

    if classes != [0, 1] or classifier.coef_.shape[0] != 1:
        raise ValueError(
            "Explanation currently supports binary labels 0 and 1."
        )

    # Extract all transformed feature values.
    transformed = feature_union.transform([normalized_url])

    feature_names = feature_union.get_feature_names_out()

    if len(feature_names) != transformed.shape[1]:
        raise RuntimeError("Feature names and transformed values do not match.")

    # Logistic Regression's binary coefficient vector corresponds to
    # the positive class, which is label 1 (phishing).
    coefficients = classifier.coef_[0]

    # Each value is one feature's additive contribution to the
    # model's phishing log-odds.
    weighted_features = transformed.multiply(coefficients).tocsr()

    feature_values = extract_url_features(normalized_url)

    contributions = []

    for index, contribution in zip(
        weighted_features.indices,
        weighted_features.data,
    ):
        contribution = float(contribution)

        if contribution == 0:
            continue

        feature_name = str(feature_names[index])

        contributions.append({
            "feature": feature_name,
            "description": describe_feature(
                feature_name,
                feature_values,
            ),
            "contribution": contribution,
            "direction": (
                "phishing"
                if contribution > 0
                else "legitimate"
            ),
        })

    # Sort the largest positive and negative contributions separately.
    phishing_support = sorted(
        [item for item in contributions if item["contribution"] > 0],
        key=lambda item: item["contribution"],
        reverse=True,
    )

    legitimate_support = sorted(
        [item for item in contributions if item["contribution"] < 0],
        key=lambda item: item["contribution"],
    )

    predicted_label = int(classifier.predict(transformed)[0])

    probabilities = classifier.predict_proba(transformed)[0]

    phishing_probability = float(probabilities[1])

    decision_score = float(
        classifier.decision_function(transformed)[0]
    )

    intercept = float(classifier.intercept_[0])

    supporting = (
        phishing_support if predicted_label == 1
        else legitimate_support
    )

    opposing = (
        legitimate_support if predicted_label == 1
        else phishing_support
    )

    reasons = []

    for item in supporting[:top_n]:
        reasons.append(
            "The "
            + item["description"]
            + " pushed the model toward "
            + item["direction"]
            + " classification."
        )

    if not reasons:
        reasons.append(
            "No non-zero feature contribution was available "
            "to generate a specific explanation."
        )

    return {
        "method": "logistic_regression_additive_feature_contributions",
        "verdict": (
            "phishing"
            if predicted_label == 1
            else "legitimate"
        ),
        "phishing_probability": phishing_probability,
        "decision_score": decision_score,
        "intercept": intercept,
        "contribution_sum": float(
            weighted_features.sum()
        ),
        "top_supporting_features": supporting[:top_n],
        "top_opposing_features": opposing[:top_n],
        "reasons": reasons,
        "explanation_limitations": (
            "Contributions describe the fitted model's log-odds, "
            "not causal proof or a guarantee that a URL is safe. "
            "Character n-grams may be fragments rather than "
            "meaningful words."
        ),
    }
