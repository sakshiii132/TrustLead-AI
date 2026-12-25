from collections import defaultdict
from datetime import datetime, timezone

from app.database.db import get_connection, is_postgres






def get_source_identity(claim: dict) -> str:
    """Identify a source using its domain or normalized source name."""

    from urllib.parse import urlparse

    source_url = claim.get("source_url")

    if source_url:
        hostname = urlparse(str(source_url)).hostname

        if hostname:
            hostname = hostname.lower().removeprefix("www.")
            return hostname

    return str(claim.get("source") or "").strip().casefold()


def assess_information_freshness(checked_at: str | None) -> dict:
    """Classify evidence freshness using transparent age thresholds."""

    if not checked_at:
        return {
            "status": "unknown",
            "age_days": None,
            "reason": "No verification date was provided."
        }

    try:
        checked_date = datetime.fromisoformat(
            str(checked_at).replace("Z", "+00:00")
        )

        if checked_date.tzinfo is None:
            checked_date = checked_date.replace(tzinfo=timezone.utc)

        current_time = datetime.now(timezone.utc)
        age_days = (current_time - checked_date).days

        if age_days < 0:
            return {
                "status": "invalid_date",
                "age_days": age_days,
                "reason": "The verification date is in the future."
            }

        if age_days <= 30:
            status = "fresh"
            reason = "Evidence was checked within the last 30 days."
        elif age_days <= 90:
            status = "aging"
            reason = "Evidence is between 31 and 90 days old."
        else:
            status = "stale"
            reason = "Evidence is more than 90 days old and should be rechecked."

        return {
            "status": status,
            "age_days": age_days,
            "reason": reason
        }

    except (ValueError, TypeError, OverflowError):
        return {
            "status": "unknown",
            "age_days": None,
            "reason": "The verification date could not be interpreted."
        }


def assess_source_reliability(source_type: str) -> dict:
    """Provide a transparent, rule-based source assessment."""

    assessments = {
        "regulatory_filing": {
            "level": "high",
            "score": 90,
            "reason": "Formal regulatory disclosure with an identifiable filing record."
        },
        "official_website": {
            "level": "high",
            "score": 85,
            "reason": "First-party source published by the company."
        },
        "customer_crm": {
            "level": "medium",
            "score": 70,
            "reason": "Customer-provided internal data; accuracy depends on CRM maintenance."
        },
        "third_party_directory": {
            "level": "medium",
            "score": 55,
            "reason": "External directory data may be aggregated or outdated."
        },
        "unknown": {
            "level": "limited",
            "score": 30,
            "reason": "Source type is unknown and cannot yet be assessed."
        }
    }

    normalized_type = (source_type or "unknown").strip().lower()
    assessment = assessments.get(normalized_type, assessments["unknown"])

    return {
        "source_type": normalized_type,
        **assessment
    }


def save_evidence(records: list[dict]) -> int:
    """Save submitted evidence records to SQLite."""

    with get_connection() as connection:
        connection.executemany(
            """
            INSERT INTO evidence_history (
                company, field, value, source, source_type,
                source_url, checked_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    record["company"],
                    record["field"],
                    record["value"],
                    record["source"],
                    record.get("source_type") or "unknown",
                    str(record["source_url"]) if record.get("source_url") else None,
                    record.get("checked_at")
                )
                for record in records
            ]
        )

    return len(records)




def save_dataset_evidence(dataset_id: str, records: list[dict]) -> int:
    """Save dataset claims without duplicating them on repeated analysis."""

    if not records:
        return 0

    if is_postgres():
        query = """
            INSERT INTO evidence_history (
                company, field, value, source, source_type,
                source_url, checked_at, dataset_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (
                dataset_id,
                (LOWER(company)),
                (LOWER(field)),
                value
            )
            WHERE dataset_id IS NOT NULL
            DO UPDATE SET
                source = excluded.source,
                source_type = excluded.source_type,
                source_url = excluded.source_url,
                checked_at = excluded.checked_at,
                recorded_at = CURRENT_TIMESTAMP
        """
    else:
        query = """
            INSERT INTO evidence_history (
                company, field, value, source, source_type,
                source_url, checked_at, dataset_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (
                dataset_id,
                company COLLATE NOCASE,
                field COLLATE NOCASE,
                value
            )
            WHERE dataset_id IS NOT NULL
            DO UPDATE SET
                source = excluded.source,
                source_type = excluded.source_type,
                source_url = excluded.source_url,
                checked_at = excluded.checked_at,
                recorded_at = CURRENT_TIMESTAMP
        """

    parameters = [
        (
            record["company"],
            record["field"],
            record["value"],
            record["source"],
            record.get("source_type") or "unknown",
            str(record["source_url"]) if record.get("source_url") else None,
            record.get("checked_at"),
            dataset_id
        )
        for record in records
    ]

    with get_connection() as connection:
        connection.executemany(query, parameters)

    return len(records)


def calculate_evidence_strength(claims: list[dict], status: str) -> dict:
    """Calculate an explainable evidence-strength score from 0 to 100."""

    distinct_sources = {
        get_source_identity(claim)
        for claim in claims
    }

    source_count = len(distinct_sources)

    source_points = min(source_count, 3) / 3 * 25

    if status == "consistent":
        agreement_points = 30
    elif status == "conflict":
        agreement_points = 0
    else:
        agreement_points = 10

    reliability_scores = [
        claim["source_reliability"]["score"]
        for claim in claims
    ]

    average_reliability = (
        sum(reliability_scores) / len(reliability_scores)
        if reliability_scores else 0
    )

    reliability_points = average_reliability / 100 * 25

    freshness_points_map = {
        "fresh": 20,
        "aging": 12,
        "stale": 0,
        "unknown": 5,
        "invalid_date": 0
    }

    freshness_points = (
        sum(
            freshness_points_map.get(
                claim["freshness"]["status"], 0
            )
            for claim in claims
        ) / len(claims) if claims else 0
    )

    score = round(
        source_points
        + agreement_points
        + reliability_points
        + freshness_points
    )

    return {
        "score": score,
        "label": (
            "strong" if score >= 75
            else "moderate" if score >= 50
            else "weak"
        ),
        "breakdown": {
            "independent_source_points": round(source_points, 2),
            "agreement_points": agreement_points,
            "reliability_points": round(reliability_points, 2),
            "freshness_points": round(freshness_points, 2)
        },
        "explanation": (
            "This is a rule-based evidence-strength score, "
            "not a probability that the information is true."
        )
    }




def normalize_claim_value(field: str, value: str) -> str:
    """Normalize values while preserving currency identity."""

    import re

    normalized = str(value).strip().casefold()
    field = field.strip().casefold()

    if field in {"employees", "employee_count", "headcount"}:
        cleaned = normalized.replace(",", "")
        match = re.search(r"\d+(?:\.\d+)?", cleaned)

        if match:
            return str(float(match.group()))

    if field in {"revenue", "annual_revenue"}:
        text = normalized.replace(",", "").strip()

        currency_codes = {
            "usd", "eur", "gbp", "inr", "cad", "aud", "chf",
            "cny", "sgd", "aed", "sar", "jpy", "nzd", "hkd",
            "sek", "nok", "dkk", "brl", "mxn", "zar", "krw",
            "rub", "try", "idr", "myr", "thb", "php", "pln",
            "czk", "huf", "ils", "egp", "ngn", "pkr", "bdt",
            "lkr", "vnd", "qar", "kwd", "bhd", "omr"
        }

        currency = None

        # Prefer explicit ISO currency codes.
        for code in currency_codes:
            if re.search(rf"\b{code}\b", text):
                currency = code.upper()
                text = re.sub(rf"\b{code}\b", " ", text)
                break

        # Recognize common symbols without relying on file encoding.
        symbol_map = {
            chr(36): None,
            chr(0x20AC): "EUR",
            chr(0x00A3): "GBP",
            chr(0x20B9): "INR",
            chr(0x00A5): None
        }

        if currency is None:
            for symbol, code in symbol_map.items():
                if symbol in text:
                    currency = code
                    text = text.replace(symbol, " ")
                    break

        # Yen/yuan symbol is ambiguous without additional context.
        if chr(0x00A5) in normalized:
            currency = None

        units = {
            "thousand": 1_000, "k": 1_000,
            "million": 1_000_000, "m": 1_000_000,
            "billion": 1_000_000_000, "b": 1_000_000_000,
            "lakh": 100_000, "lac": 100_000,
            "crore": 10_000_000, "cr": 10_000_000
        }

        multiplier = 1

        for unit, factor in units.items():
            if unit in {"k", "m", "b"}:
                pattern = rf"(?<=\d){unit}\b"
            else:
                pattern = rf"\b{unit}\b"

            if re.search(pattern, text):
                multiplier = factor
                text = re.sub(pattern, " ", text)
                break

        amount_match = re.search(r"\d+(?:\.\d+)?", text)

        if amount_match and currency:
            amount = float(amount_match.group()) * multiplier
            amount_text = format(amount, "f").rstrip("0").rstrip(".")
            return f"{currency}:{amount_text}"

        return "REVIEW:" + normalized

    return " ".join(normalized.split())



def analyze_evidence(records: list[dict]) -> dict:
    """
    Compare company claims from different sources.
    Repeated claims from the same source do not count
    as independent confirmation.
    """

    grouped_claims = defaultdict(list)

    for record in records:
        company = str(record.get("company") or "").strip()
        field = str(record.get("field") or "").strip().lower()
        value = str(record.get("value") or "").strip()
        source = str(record.get("source") or "").strip()

        source_url = record.get("source_url")
        checked_at = record.get("checked_at")
        source_type = record.get("source_type") or "unknown"

        if not all([company, field, value, source]):
            continue

        key = (company.casefold(), field)

        grouped_claims[key].append({
            "company": company,
            "field": field,
            "value": value,
            "source": source,
            "source_url": str(source_url) if source_url else None,
            "checked_at": checked_at,
            "source_reliability": assess_source_reliability(source_type),
            "freshness": assess_information_freshness(checked_at)
        })

    results = []
    conflicts = []
    consistent = []
    insufficient_evidence = []
    requires_review_results = []

    for (company_key, field), claims in grouped_claims.items():

        normalized_values = []

        for claim in claims:
            normalized_value = normalize_claim_value(
                field, claim["value"]
            )

            claim["normalized_value"] = normalized_value
            normalized_values.append(normalized_value)

        requires_review = any(
            value.startswith("REVIEW:")
            for value in normalized_values
        )

        comparable_values = {
            value for value in normalized_values
            if not value.startswith("REVIEW:")
        }

        seen_sources = set()
        duplicate_source_count = 0

        for claim in claims:
            identity = get_source_identity(claim)
            claim["source_identity"] = identity
            claim["is_duplicate_source"] = identity in seen_sources

            if claim["is_duplicate_source"]:
                duplicate_source_count += 1

            seen_sources.add(identity)

        distinct_sources = seen_sources

        if requires_review:
            status = "requires_review"
        elif len(comparable_values) > 1:
            status = "conflict"
        elif len(distinct_sources) >= 2:
            status = "consistent"
        else:
            status = "insufficient_evidence"

        result = {
            "company": claims[0]["company"],
            "field": field,
            "claims": claims,
            "status": status,
            "source_count": len(distinct_sources),
            "duplicate_source_count": duplicate_source_count,
            "evidence_strength": calculate_evidence_strength(claims, status)
        }

        results.append(result)

        if status == "conflict":
            conflicts.append(result)
        elif status == "consistent":
            consistent.append(result)
        elif status == "requires_review":
            requires_review_results.append(result)
        else:
            insufficient_evidence.append(result)

    return {
        "total_claim_groups": len(results),
        "conflict_count": len(conflicts),
        "consistent_count": len(consistent),
        "insufficient_evidence_count": len(insufficient_evidence),
        "requires_review_count": len(requires_review_results),
        "results": results,
        "conflicts": conflicts,
        "consistent": consistent,
        "insufficient_evidence": insufficient_evidence,
        "requires_review": requires_review_results
    }


def save_conflict_resolution(
    company: str,
    field: str,
    selected_value: str,
    reviewer: str,
    reason: str | None = None
) -> dict:
    """Persist a human-reviewed conflict resolution."""

    with get_connection() as connection:
        if is_postgres():
            cursor = connection.execute(
                """
                INSERT INTO conflict_resolutions (
                    company, field, selected_value, reviewer, reason
                )
                VALUES (?, ?, ?, ?, ?)
                RETURNING id
                """,
                (company, field, selected_value, reviewer, reason)
            )
            resolution_id = cursor.fetchone()["id"]
        else:
            cursor = connection.execute(
                """
                INSERT INTO conflict_resolutions (
                    company, field, selected_value, reviewer, reason
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (company, field, selected_value, reviewer, reason)
            )
            resolution_id = cursor.lastrowid

    return {
        "id": resolution_id,
        "company": company,
        "field": field,
        "selected_value": selected_value,
        "reviewer": reviewer,
        "reason": reason
    }


def get_conflict_resolution_history(
    company: str | None = None
) -> list[dict]:
    """Retrieve saved conflict resolutions, optionally filtered by company."""

    with get_connection() as connection:
        if company:
            rows = connection.execute(
                """
                SELECT id, company, field, selected_value,
                       reviewer, reason, resolved_at
                FROM conflict_resolutions
                WHERE LOWER(company) = LOWER(?)
                ORDER BY resolved_at DESC
                """,
                (company.strip(),)
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, company, field, selected_value,
                       reviewer, reason, resolved_at
                FROM conflict_resolutions
                ORDER BY resolved_at DESC
                """
            ).fetchall()

    return [dict(row) for row in rows]


def get_evidence_history(company: str | None = None) -> list[dict]:
    """Retrieve saved evidence records, optionally filtered by company."""

    with get_connection() as connection:
        if company:
            rows = connection.execute(
                """
                SELECT id, company, field, value, source,
                       source_type, source_url, checked_at, recorded_at
                FROM evidence_history
                WHERE LOWER(company) = LOWER(?)
                ORDER BY recorded_at DESC
                """,
                (company.strip(),)
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, company, field, value, source,
                       source_type, source_url, checked_at, recorded_at
                FROM evidence_history
                ORDER BY recorded_at DESC
                """
            ).fetchall()

    return [dict(row) for row in rows]
