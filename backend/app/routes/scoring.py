
from fastapi import APIRouter, UploadFile, File, HTTPException
import pandas as pd
from io import BytesIO

from app.services.lead_scoring import analyze_leads

router = APIRouter(
    prefix="/api/scoring",
    tags=["Lead Scoring"]
)


@router.post("/analyze")
async def score_dataset(file: UploadFile = File(...)):
    filename = file.filename or ""

    if not filename.lower().endswith((".csv", ".xlsx")):
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported."
        )

    contents = await file.read()

    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds 10 MB limit."
        )

    try:
        if filename.lower().endswith(".csv"):
            df = pd.read_csv(BytesIO(contents))
        else:
            df = pd.read_excel(BytesIO(contents))
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the uploaded file."
        )

    if df.empty:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file contains no records."
        )

    required_columns = {
        "company", "industry", "location",
        "employees", "revenue", "email"
    }

    missing_columns = required_columns - set(df.columns.str.lower())

    if missing_columns:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required columns: {sorted(missing_columns)}"
        )

    # Normalize column names for consistent scoring.
    df.columns = df.columns.str.strip().str.lower()

    report = analyze_leads(df)

    return {
        "status": "success",
        "message": "Lead scoring completed.",
        "filename": filename,
        "report": report
    }
