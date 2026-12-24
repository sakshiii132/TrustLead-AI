
from fastapi import APIRouter, UploadFile, File, HTTPException
import pandas as pd
from io import BytesIO

from app.services.privacy import analyze_privacy

router = APIRouter(
    prefix="/api/privacy",
    tags=["Privacy Analysis"]
)


@router.post("/analyze")
async def privacy_analysis(file: UploadFile = File(...)):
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

    report = analyze_privacy(df)

    return {
        "status": "success",
        "message": "Privacy analysis completed.",
        "filename": filename,
        "report": report
    }
