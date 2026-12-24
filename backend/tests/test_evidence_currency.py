import pytest

from app.services.evidence import analyze_evidence


@pytest.mark.parametrize(
    "value_a,value_b,expected_status",
    [
        ("USD 5M", "USD 5 million", "consistent"),
        ("USD 5M", "EUR 5M", "conflict"),
        ("INR 5 crore", "INR 50 million", "consistent"),
        ("$5M", "USD 5M", "requires_review"),
        ("5 million", "5 million", "requires_review"),
    ],
)
def test_currency_aware_revenue_comparison(
    value_a, value_b, expected_status
):
    records = [
        {
            "company": "CurrencyTest",
            "field": "revenue",
            "value": value_a,
            "source": "Source A"
        },
        {
            "company": "CurrencyTest",
            "field": "revenue",
            "value": value_b,
            "source": "Source B"
        }
    ]

    report = analyze_evidence(records)

    assert report["total_claim_groups"] == 1
    assert report["results"][0]["status"] == expected_status


def test_currency_normalization_preserves_original_values():
    records = [
        {
            "company": "CurrencyTest",
            "field": "revenue",
            "value": "USD 5M",
            "source": "Source A"
        },
        {
            "company": "CurrencyTest",
            "field": "revenue",
            "value": "USD 5 million",
            "source": "Source B"
        }
    ]

    report = analyze_evidence(records)
    claims = report["results"][0]["claims"]

    assert [claim["value"] for claim in claims] == [
        "USD 5M",
        "USD 5 million"
    ]

    assert [claim["normalized_value"] for claim in claims] == [
        "USD:5000000",
        "USD:5000000"
    ]
