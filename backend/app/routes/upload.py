
import io
import json
from pathlib import Path
from uuid import uuid4

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.database.db import get_connection

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_PREVIEW_ROWS = 10
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}


@router.post("/api/upload")
async def upload_dataset(file: UploadFile = File(...)):
    """
    Upload a CSV or Excel dataset and return
    its structure and a limited preview.
    """

    # 1. Validate filename and extension
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported."
        )

    # 2. Read the uploaded file with a size limit
    contents = await file.read(MAX_FILE_SIZE + 1)

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size must not exceed 10 MB."
        )

    # 3. Read the file using Pandas
    try:
        file_stream = io.BytesIO(contents)

        if extension == ".csv":
            df = pd.read_csv(file_stream)
        else:
            df = pd.read_excel(file_stream, engine="openpyxl")

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the file. Please check its format."
        )

    # 4. Validate dataset structure
    if df.empty:
        raise HTTPException(
            status_code=400,
            detail="The dataset contains no records."
        )

    if len(df.columns) > 100:
        raise HTTPException(
            status_code=400,
            detail="The dataset contains too many columns."
        )

    if any(str(column).strip() == "" for column in df.columns):
        raise HTTPException(
            status_code=400,
            detail="The dataset contains empty column names."
        )

    # 5. Generate a limited preview
    preview_df = df.head(MAX_PREVIEW_ROWS).astype(object)
    preview_df = preview_df.where(pd.notna(preview_df), None)

    preview = preview_df.to_dict(orient="records")

    # 6. Persist the complete dataset for reuse across dashboards
    dataset_id = str(uuid4())
    filename = Path(file.filename).name
    file_type = extension.replace(".", "").upper()
    columns = [str(column) for column in df.columns]

    records_df = df.astype(object)
    records_df = records_df.where(pd.notna(records_df), None)
    records = records_df.to_dict(orient="records")

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO datasets (
                id, filename, file_type,
                total_records, total_columns, columns_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                dataset_id,
                filename,
                file_type,
                int(len(df)),
                int(len(df.columns)),
                json.dumps(columns)
            )
        )

        connection.executemany(
            """
            INSERT INTO dataset_records (
                dataset_id, row_number, record_json
            )
            VALUES (?, ?, ?)
            """,
            [
                (
                    dataset_id,
                    index,
                    json.dumps(record, default=str)
                )
                for index, record in enumerate(records, start=1)
            ]
        )

    # 7. Return dataset information
    return {
        "status": "success",
        "message": "Dataset uploaded and saved successfully.",
        "dataset_id": dataset_id,
        "filename": filename,
        "file_type": file_type,
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "columns": columns,
        "preview_rows": len(preview),
        "preview": preview
    }

@router.get("/api/datasets/{dataset_id}")
async def get_dataset(dataset_id: str):
    """Retrieve a previously uploaded dataset and its records."""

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
            SELECT row_number, record_json
            FROM dataset_records
            WHERE dataset_id = ?
            ORDER BY row_number
            """,
            (dataset_id,)
        ).fetchall()

    return {
        "status": "success",
        "dataset": {
            "dataset_id": dataset["id"],
            "filename": dataset["filename"],
            "file_type": dataset["file_type"],
            "total_records": dataset["total_records"],
            "total_columns": dataset["total_columns"],
            "columns": json.loads(dataset["columns_json"]),
            "uploaded_at": dataset["uploaded_at"]
        },
        "records": [
            {
                "row_number": row["row_number"],
                **json.loads(row["record_json"])
            }
            for row in rows
        ]
    }
