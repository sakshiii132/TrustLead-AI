import io
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.data_quality import analyze_data_quality

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}


@router.post("/api/analyze")
async def analyze_dataset(file: UploadFile = File(...)):
    """Upload a dataset and generate a data-quality report."""

    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported."
        )

    contents = await file.read(MAX_FILE_SIZE + 1)

    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size must not exceed 10 MB."
        )

    try:
        file_stream = io.BytesIO(contents)

        if extension == ".csv":
            df = pd.read_csv(file_stream, encoding="utf-8-sig")
        else:
            df = pd.read_excel(file_stream, engine="openpyxl")

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the uploaded dataset."
        )

    if df.empty:
        raise HTTPException(
            status_code=400,
            detail="Dataset contains no records."
        )

    if len(df.columns) > 100:
        raise HTTPException(
            status_code=400,
            detail="Dataset contains too many columns."
        )

    try:
        report = analyze_data_quality(df)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {
        "status": "success",
        "message": "Data quality analysis completed.",
        "filename": Path(file.filename).name,
        "report": report
    }
