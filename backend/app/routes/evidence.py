from fastapi import APIRouter, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, HttpUrl
from typing import Optional
from io import StringIO
import csv
import json
from datetime import datetime, timezone

from app.database.db import get_connection

from app.services.evidence import (
    analyze_evidence,
    save_evidence,
    save_dataset_evidence,
    save_conflict_resolution,
    get_conflict_resolution_history,
    get_evidence_history
)

router = APIRouter(
    prefix="/api/evidence",
    tags=["Evidence & Conflict Intelligence"]
)


class EvidenceRecord(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    field: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=500)
    source: str = Field(min_length=1, max_length=200)
    source_type: str = Field(default="unknown", max_length=100)
    source_url: Optional[HttpUrl] = None
    checked_at: Optional[str] = None


class EvidenceRequest(BaseModel):
    records: list[EvidenceRecord] = Field(min_length=1, max_length=1000)


@router.post("/analyze")
def evidence_analysis(request: EvidenceRequest):
    records = [
        record.model_dump(mode="json")
        for record in request.records
    ]

    saved_records = save_evidence(records)
    report = analyze_evidence(records)

    return {
        "status": "success",
        "message": "Evidence analysis completed.",
        "saved_records": saved_records,
        "report": report
    }


class ConflictResolutionRequest(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    field: str = Field(min_length=1, max_length=100)
    selected_value: str = Field(min_length=1, max_length=500)
    reviewer: str = Field(min_length=1, max_length=200)
    reason: Optional[str] = Field(default=None, max_length=1000)


@router.post("/resolve")
def resolve_evidence_conflict(request: ConflictResolutionRequest):
    resolution = save_conflict_resolution(
        company=request.company,
        field=request.field,
        selected_value=request.selected_value,
        reviewer=request.reviewer,
        reason=request.reason
    )

    return {
        "status": "success",
        "message": "Conflict resolution saved successfully.",
        "resolution": resolution
    }


@router.get("/history")
def conflict_resolution_history(company: Optional[str] = None):
    history = get_conflict_resolution_history(company)

    return {
        "status": "success",
        "total_records": len(history),
        "history": history
    }

@router.get("/export/json")
def export_evidence_json(company: Optional[str] = None):
    evidence = get_evidence_history(company)
    resolutions = get_conflict_resolution_history(company)

    analysis = analyze_evidence(evidence)

    report = {
        "application": "TRUSTLEAD AI",
        "report_type": "Evidence Intelligence Report",
        "company_filter": company,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "total_evidence_records": len(evidence),
        "total_resolutions": len(resolutions),
        "total_claim_groups": analysis["total_claim_groups"],
        "evidence": evidence,
        "analysis": analysis,
        "conflict_resolutions": resolutions
    }

    return JSONResponse(
        content=jsonable_encoder(report),
        headers={
            "Content-Disposition": 'attachment; filename="trustlead_evidence_report.json"'
        }
    )



@router.get("/export/csv")
def export_evidence_csv(company: Optional[str] = None):
    evidence = get_evidence_history(company)
    resolutions = get_conflict_resolution_history(company)

    report = analyze_evidence(evidence)

    analysis_lookup = {
        (item["company"].casefold(), item["field"].casefold()): item
        for item in report["results"]
    }

    # History is newest-first. Keep the latest resolution per field.
    resolution_lookup = {}

    for item in resolutions:
        key = (item["company"].casefold(), item["field"].casefold())
        resolution_lookup.setdefault(key, item)

    def safe_csv_cell(value):
        """Prevent spreadsheet formula injection in untrusted text."""
        if value is None:
            return ""

        if isinstance(value, str):
            if value.lstrip().startswith(("=", "+", "-", "@")):
                return "'" + value

        return value

    output = StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Company",
        "Field",
        "Original Value",
        "Normalized Value",
        "Source",
        "Source Identity",
        "Source Type",
        "Source URL",
        "Source Reliability",
        "Reliability Score",
        "Reliability Explanation",
        "Freshness",
        "Age in Days",
        "Checked At",
        "Recorded At",
        "Evidence Status",
        "Independent Source Count",
        "Duplicate Source Count",
        "Evidence Strength Score",
        "Evidence Strength Label",
        "Evidence Strength Explanation",
        "Selected Value",
        "Reviewer",
        "Resolution Reason",
        "Resolved At"
    ])

    for record in evidence:
        group_key = (
            record["company"].casefold(),
            record["field"].casefold()
        )

        result = analysis_lookup.get(group_key, {})
        resolution = resolution_lookup.get(group_key, {})

        claim = next(
            (
                item for item in result.get("claims", [])
                if item["value"] == record["value"]
                and item["source"] == record["source"]
                and item.get("source_url") == record.get("source_url")
                and item.get("checked_at") == record.get("checked_at")
            ),
            {}
        )

        reliability = claim.get("source_reliability", {})
        freshness = claim.get("freshness", {})
        strength = result.get("evidence_strength", {})

        row = [
            record["company"],
            record["field"],
            record["value"],
            claim.get("normalized_value", ""),
            record["source"],
            claim.get("source_identity", ""),
            record["source_type"],
            record["source_url"],
            reliability.get("level", ""),
            reliability.get("score", ""),
            reliability.get("reason", ""),
            freshness.get("status", ""),
            freshness.get("age_days", ""),
            record["checked_at"],
            record["recorded_at"],
            result.get("status", ""),
            result.get("source_count", ""),
            result.get("duplicate_source_count", ""),
            strength.get("score", ""),
            strength.get("label", ""),
            strength.get("explanation", ""),
            resolution.get("selected_value", ""),
            resolution.get("reviewer", ""),
            resolution.get("reason", ""),
            resolution.get("resolved_at", "")
        ]

        writer.writerow([safe_csv_cell(value) for value in row])

    output.seek(0)

    filename = "trustlead_evidence_report.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )

@router.post("/dataset/{dataset_id}/analyze")
def analyze_uploaded_dataset(dataset_id: str):
    """Convert uploaded company attributes into evidence claims."""

    with get_connection() as connection:
        dataset = connection.execute(
            "SELECT * FROM datasets WHERE id = ?",
            (dataset_id,)
        ).fetchone()

        if dataset is None:
            raise HTTPException(
                status_code=404,
                detail="Dataset not found."
            )

        rows = connection.execute(
            """
            SELECT record_json
            FROM dataset_records
            WHERE dataset_id = ?
            ORDER BY row_number
            """,
            (dataset_id,)
        ).fetchall()

    records = []
    company_aliases = {
        "company",
        "company_name",
        "organization",
        "organization_name"
    }

    excluded_fields = {
        "email",
        "email_address",
        "phone",
        "phone_number",
        "contact",
        "contact_name",
        "first_name",
        "last_name"
    }

    for row in rows:
        uploaded_record = json.loads(row["record_json"])

        normalized_columns = {
            str(key).strip().lower().replace(" ", "_"): key
            for key in uploaded_record
        }

        company_column = next(
            (
                original
                for normalized, original in normalized_columns.items()
                if normalized in company_aliases
            ),
            None
        )

        if company_column is None:
            raise HTTPException(
                status_code=400,
                detail="Dataset must contain a company name column."
            )

        company = str(uploaded_record.get(company_column) or "").strip()

        if not company:
            continue

        for column, value in uploaded_record.items():
            field = str(column).strip()
            normalized_field = field.lower().replace(" ", "_")

            if normalized_field in company_aliases | excluded_fields:
                continue

            if value is None or str(value).strip() == "":
                continue

            records.append({
                "company": company,
                "field": field,
                "value": str(value).strip(),
                "source": f"Uploaded dataset: {dataset['filename']}",
                "source_type": "unknown",
                "source_url": None,
                "checked_at": None
            })

    if not records:
        raise HTTPException(
            status_code=400,
            detail="No company attributes were available for evidence analysis."
        )

    saved_records = save_dataset_evidence(dataset_id, records)
    report = analyze_evidence(records)

    return {
        "status": "success",
        "message": "Uploaded dataset analyzed successfully.",
        "dataset_id": dataset_id,
        "filename": dataset["filename"],
        "companies_processed": len({
            record["company"] for record in records
        }),
        "evidence_claims": len(records),
        "saved_records": saved_records,
        "report": report
    }


