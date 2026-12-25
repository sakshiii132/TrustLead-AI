import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.database.db import get_connection
from app.services.website_verification import validate_public_url
from app.services.website_intelligence import scan_public_website


router = APIRouter(
    prefix="/api/website-intelligence",
    tags=["Website Intelligence"],
)


class WebsiteScanRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


@router.post("/scan")
def scan_website(request: WebsiteScanRequest):
    """
    Scan a publicly accessible company website.

    Successful scan results are stored in scan history.
    Extracted information remains unverified and is not
    automatically saved as evidence.
    """

    try:
        validate_public_url(request.url)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from None

    try:
        result = scan_public_website(request.url)
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from None
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="The website could not be scanned due to an internal processing error.",
        ) from None

    scan_id = str(uuid4())

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO website_scan_history (
                    id,
                    requested_url,
                    status,
                    result_json,
                    scanned_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    scan_id,
                    request.url,
                    "restricted" if result.get("status") == "restricted" else "completed",
                    json.dumps(result, ensure_ascii=False, default=str),
                    datetime.now(timezone.utc).replace(tzinfo=None).isoformat(
                        timespec="microseconds"
                    ),
                ),
            )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="The website scan completed, but its history could not be saved.",
        ) from None

    return result


@router.get("/history")
def get_website_scan_history(limit: int = 50):
    """
    Retrieve recent website scans, newest first.
    Maximum 100 records per request.
    """

    limit = max(1, min(limit, 100))

    try:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT id, requested_url, status, result_json, scanned_at
                FROM website_scan_history
                ORDER BY scanned_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        history = []

        for row in rows:
            history.append({
                "id": row["id"],
                "requested_url": row["requested_url"],
                "status": row["status"],
                "result": json.loads(row["result_json"]),
                "scanned_at": str(row["scanned_at"]),
            })

        return {
            "total": len(history),
            "history": history,
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Website scan history could not be retrieved.",
        ) from None
