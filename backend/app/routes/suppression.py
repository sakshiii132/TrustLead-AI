import sqlite3
import psycopg

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.suppression import (
    add_suppression_record,
    get_suppression_records,
    deactivate_suppression_record,
    check_suppression,
    record_outreach,
    check_previous_outreach,
    SuppressedContactError
)

router = APIRouter(
    prefix="/api/suppression",
    tags=["Outreach Risk & Suppression Guard"]
)


class SuppressionRequest(BaseModel):
    entity_type: str
    identifier: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=1000)
    added_by: str = Field(min_length=1, max_length=200)
    organization_id: str = Field(default="default", min_length=1, max_length=200)


class SuppressionCheckRequest(BaseModel):
    entity_type: str
    identifier: str = Field(min_length=1, max_length=500)
    organization_id: str = Field(default="default", min_length=1, max_length=200)


class OutreachRequest(BaseModel):
    entity_type: str
    identifier: str = Field(min_length=1, max_length=500)
    channel: str = Field(min_length=1, max_length=100)
    campaign: str | None = Field(default=None, max_length=200)
    outcome: str = Field(default="contacted", max_length=100)
    organization_id: str = Field(default="default", min_length=1, max_length=200)


@router.post("/add")
def add_suppression(request: SuppressionRequest):
    try:
        record = add_suppression_record(
            entity_type=request.entity_type,
            identifier=request.identifier,
            reason=request.reason,
            added_by=request.added_by,
            organization_id=request.organization_id
        )

        return {
            "status": "success",
            "message": "Suppression record created.",
            "record": record
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except (sqlite3.IntegrityError, psycopg.IntegrityError):
        raise HTTPException(
            status_code=409,
            detail="This identifier is already on the suppression list."
        )



@router.get("/records")
def list_suppression_records(
    organization_id: str = "default",
    entity_type: str | None = None,
    active: bool | None = None
):
    try:
        records = get_suppression_records(
            organization_id=organization_id,
            entity_type=entity_type,
            active=active
        )

        return {
            "status": "success",
            "total_records": len(records),
            "records": records
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.patch("/records/{record_id}/deactivate")
def deactivate_suppression(record_id: int, organization_id: str = "default"):
    record = deactivate_suppression_record(
        record_id=record_id,
        organization_id=organization_id
    )

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Active suppression record not found."
        )

    return {
        "status": "success",
        "message": "Suppression record deactivated.",
        "record": record
    }


@router.post("/check")
def check_suppression_status(request: SuppressionCheckRequest):
    try:
        result = check_suppression(
            entity_type=request.entity_type,
            identifier=request.identifier,
            organization_id=request.organization_id
        )

        return {
            "status": "success",
            **result
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/outreach")
def create_outreach_record(request: OutreachRequest):
    try:
        record = record_outreach(
            entity_type=request.entity_type,
            identifier=request.identifier,
            channel=request.channel,
            campaign=request.campaign,
            outcome=request.outcome,
            organization_id=request.organization_id
        )

        return {
            "status": "success",
            "message": "Outreach activity recorded.",
            "record": record
        }

    except SuppressedContactError as error:
        raise HTTPException(status_code=409, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/outreach/check")
def check_outreach_history(request: SuppressionCheckRequest):
    try:
        result = check_previous_outreach(
            entity_type=request.entity_type,
            identifier=request.identifier,
            organization_id=request.organization_id
        )

        return {
            "status": "success",
            **result
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
