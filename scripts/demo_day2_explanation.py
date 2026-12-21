
"""Demonstrate Day 2 prediction explanations."""

import json

from app.ml.predict_day2 import predict_day2_url


def main():
    test_urls = [
        "https://example.com/login",
        "http://192.0.2.10/verify-account",
        "https://example.org/",
    ]

    for url in test_urls:
        print("\n" + "=" * 60)
        print("SUBMITTED URL:", url)

        result = predict_day2_url(url)

        print("\nVERDICT:", result["verdict"])
        print(
            "CONFIDENCE:",
            f"{result['confidence']:.4f}",
        )
        print(
            "PHISHING PROBABILITY:",
            f"{result['phishing_probability']:.4f}",
        )

        print("\nPLAIN-ENGLISH EXPLANATIONS:")

        for reason in result["explanation"]["reasons"]:
            print("-", reason)

        print("\nTOP SUPPORTING FEATURES:")

        print(
            json.dumps(
                result["explanation"][
                    "top_supporting_features"
                ],
                indent=4,
            )
        )

        print("\nTOP OPPOSING FEATURES:")

        print(
            json.dumps(
                result["explanation"][
                    "top_opposing_features"
                ],
                indent=4,
            )
        )


if __name__ == "__main__":
    main()
