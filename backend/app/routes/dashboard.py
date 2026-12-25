import json

import pandas as pd
from fastapi import APIRouter

from app.database.db import get_connection
from app.services.data_quality import analyze_data_quality


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard Metrics"]
)


@router.get("/metrics")
def get_dashboard_metrics():
    with get_connection() as connection:
        total_leads = connection.execute("""
            SELECT COUNT(*) AS total
            FROM dataset_records
        """).fetchone()["total"]

        analyzed_companies = connection.execute("""
            SELECT COUNT(DISTINCT LOWER(TRIM(company))) AS total
            FROM evidence_history
            WHERE company IS NOT NULL
              AND TRIM(company) != ''
        """).fetchone()["total"]

        evidence_records = connection.execute("""
            SELECT COUNT(*) AS total
            FROM evidence_history
        """).fetchone()["total"]

        active_suppressions = connection.execute("""
            SELECT COUNT(*) AS total
            FROM suppression_records
            WHERE organization_id = 'default'
              AND active = 1
        """).fetchone()["total"]

        latest_dataset = connection.execute("""
            SELECT id
            FROM datasets
            ORDER BY uploaded_at DESC, rowid DESC
            LIMIT 1
        """).fetchone()

        data_quality = None

        if latest_dataset:
            rows = connection.execute("""
                SELECT record_json
                FROM dataset_records
                WHERE dataset_id = ?
                ORDER BY row_number
            """, (latest_dataset["id"],)).fetchall()

            records = [json.loads(row["record_json"]) for row in rows]

            if records:
                report = analyze_data_quality(pd.DataFrame(records))
                data_quality = report["completeness_percentage"]

    return {
        "status": "success",
        "metrics": {
            "totalLeads": int(total_leads),
            "analyzedCompanies": int(analyzed_companies),
            "evidenceRecords": int(evidence_records),
            "dataQuality": data_quality,
            "websiteScans": None,
            "riskAlerts": int(active_suppressions)
        }
    }
