
import pandas as pd


def score_lead(row: dict) -> dict:
    """
    Calculate an explainable B2B lead score
    using configurable Ideal Customer Profile (ICP) rules.
    """

    score = 0
    breakdown = {}

    # 1. Industry match — 30 points
    target_industries = ["saas", "technology", "software"]

    industry = str(row.get("industry", "")).strip().lower()

    industry_score = 30 if industry in target_industries else 0
    breakdown["industry"] = industry_score
    score += industry_score

    # 2. Employee size — 25 points
    try:
        employees = float(row.get("employees", 0))
    except (ValueError, TypeError):
        employees = 0

    if 50 <= employees <= 500:
        employee_score = 25
    elif 20 <= employees < 50 or 500 < employees <= 1000:
        employee_score = 15
    else:
        employee_score = 0

    breakdown["employee_size"] = employee_score
    score += employee_score

    # 3. Geography — 15 points
    target_locations = ["mumbai", "pune", "bangalore"]

    location = str(row.get("location", "")).strip().lower()

    geography_score = 15 if location in target_locations else 0
    breakdown["geography"] = geography_score
    score += geography_score

    # 4. Revenue fit — 20 points
    try:
        revenue = float(row.get("revenue", 0))
    except (ValueError, TypeError):
        revenue = 0

    if revenue >= 5_000_000:
        revenue_score = 20
    elif revenue >= 2_000_000:
        revenue_score = 10
    else:
        revenue_score = 0

    breakdown["revenue_fit"] = revenue_score
    score += revenue_score

    # 5. Data completeness — 10 points
    required_fields = [
        "company",
        "industry",
        "location",
        "employees",
        "revenue",
        "email"
    ]

    completed_fields = sum(
        1 for field in required_fields
        if pd.notna(row.get(field))
        and str(row.get(field)).strip() != ""
    )

    completeness_score = round(
        (completed_fields / len(required_fields)) * 10
    )

    breakdown["data_completeness"] = completeness_score
    score += completeness_score

    # Lead classification
    if score >= 80:
        category = "High"
    elif score >= 50:
        category = "Medium"
    else:
        category = "Low"

    return {
        "score": score,
        "category": category,
        "score_breakdown": breakdown
    }


def analyze_leads(df: pd.DataFrame) -> dict:
    """Score every lead in the uploaded dataset."""

    results = []

    for _, row in df.iterrows():
        lead = row.to_dict()
        scoring_result = score_lead(lead)

        results.append({
            "company": str(lead.get("company", "Unknown")),
            **scoring_result
        })

    return {
        "total_leads": len(results),
        "high_priority": sum(
            1 for lead in results
            if lead["category"] == "High"
        ),
        "medium_priority": sum(
            1 for lead in results
            if lead["category"] == "Medium"
        ),
        "low_priority": sum(
            1 for lead in results
            if lead["category"] == "Low"
        ),
        "leads": results
    }
