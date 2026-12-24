"""Explain a prediction by listing the features that influenced it most."""

from app.ml.url_features import clean_url_text, extract_url_features

FEATURE_DESCRIPTIONS = {
    "url_length": "URL length",
    "hostname_length": "hostname length",
    "path_length": "path length",
    "query_length": "query length",
    "fragment_length": "fragment length",
    "hostname_dot_count": "number of dots in the hostname",
    "hostname_label_count": "number of hostname parts",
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
    "has_ip_address": "IP address used instead of a domain name",
    "has_punycode": "punycode (look-alike characters) in the hostname",
    "has_port": "port number in the URL",
    "has_nonstandard_port": "unusual port number",
    "has_query": "query string present",
    "has_fragment": "fragment present",
    "encoded_character_count": "number of %-encoded characters",
    "suspicious_keyword_count": "words such as login, verify, account",
    "has_shortener_domain": "URL-shortener domain",
    "double_slash_in_path": "double slash inside the path",
}


def describe_feature(feature_name: str, values: dict) -> str:
    """Turn an internal feature name into a readable phrase."""

    if feature_name.startswith("url_numeric__"):
        name = feature_name.split("__")[-1]
        return f"{FEATURE_DESCRIPTIONS.get(name, name)} (value: {values.get(name)})"

    if feature_name.startswith("char_tfidf__"):
        return f"the text pattern '{feature_name[len('char_tfidf__'):]}'"

    return feature_name


def explain_prediction(normalized_url: str, model, is_phishing: bool, top_n: int = 5) -> dict:
    """
    Return the features that pushed the model toward its verdict.

    For Logistic Regression, each feature adds (value x weight) to the
    phishing score. Positive numbers push toward "phishing", negative
    numbers toward "legitimate". This shows how the model reached its
    answer; it is not proof that a website is safe or dangerous.
    """
    feature_union = model.named_steps["features"]
    classifier = model.named_steps["classifier"]

    values = feature_union.transform([normalized_url])
    names = feature_union.get_feature_names_out()

    # Multiply each feature value by its learned weight.
    weighted = values.multiply(classifier.coef_[0]).tocsr()

    readable_values = extract_url_features(clean_url_text(normalized_url))

    contributions = [
        {
            "feature": str(names[index]),
            "description": describe_feature(str(names[index]), readable_values),
            "contribution": round(float(amount), 4),
        }
        for index, amount in zip(weighted.indices, weighted.data)
        if amount != 0
    ]

    # Keep the features that support the verdict, strongest first.
    if is_phishing:
        supporting = sorted(
            (item for item in contributions if item["contribution"] > 0),
            key=lambda item: item["contribution"],
            reverse=True,
        )
        direction = "phishing"
    else:
        supporting = sorted(
            (item for item in contributions if item["contribution"] < 0),
            key=lambda item: item["contribution"],
        )
        direction = "legitimate"

    top_features = supporting[:top_n]

    reasons = [
        f"Model: {item['description']} pointed towards {direction}."
        for item in top_features
    ] or ["The model found no single strong feature for this URL."]

    return {"top_features": top_features, "reasons": reasons}
