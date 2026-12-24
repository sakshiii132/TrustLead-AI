from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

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
    Extract publicly accessible company website information.

    Extracted information is returned as unverified intelligence.
    It is not automatically saved as evidence.
    """

    try:
        validate_public_url(request.url)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from None

    try:
        return scan_public_website(request.url)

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
