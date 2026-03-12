"""
Admin REST endpoints for Certificate management.
All routes require X-API-Key header authentication.

TODO (Students):
  Implement the following FastAPI route handlers:

  POST   /api/v1/certificates          → issue_certificate()
  GET    /api/v1/certificates          → list_certificates() with ?skip=0&limit=20
  GET    /api/v1/certificates/{id}     → get_certificate()
  PUT    /api/v1/certificates/{id}/revoke → revoke_certificate()
  GET    /api/v1/certificates/{id}/qrcode → return QR PNG as image/png response

  All routes must:
    - Call verify_api_key dependency (from middleware/api_key_auth.py)
    - Call the appropriate certificate_service function
    - Return proper HTTP status codes (201 for create, 200 for others, 404 if not found)

  Hint:
    router = APIRouter(prefix="/api/v1/certificates", tags=["certificates"])

    @router.post("/", status_code=201, dependencies=[Depends(verify_api_key)])
    async def create_certificate(request: CertificateCreateRequest):
        return await certificate_service.issue_certificate(request)
"""

# TODO: implement certificate router here
import base64
from fastapi import APIRouter, Depends, HTTPException, Response, Query
from app.middleware.api_key_auth import verify_api_key
from app.services import certificate_service
from app.schemas.certificate import CertificateCreateRequest, CertificateResponse, CertificateListItem
from app.services.qr_service import generate_qr_base64

router = APIRouter(prefix="/api/v1/certificates", tags=["certificates"])


@router.post("/", status_code=201, dependencies=[Depends(verify_api_key)])
async def issue_certificate(request: CertificateCreateRequest) -> CertificateResponse:
    """Issue a new certificate."""
    return await certificate_service.issue_certificate(request)


@router.get("/", dependencies=[Depends(verify_api_key)])
async def list_certificates(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100)
) -> list[CertificateListItem]:
    """List certificates with pagination."""
    certificates = await certificate_service.list_certificates(skip, limit)
    
    # Convert to CertificateListItem schema
    items = []
    for cert in certificates:
        items.append(CertificateListItem(
            certificate_id=cert["certificate_id"],
            recipient_name=cert["recipient"]["name"],
            course_title=cert["certificate"]["title"],
            issued_at=cert["issued_at"],
            status=cert["status"]
        ))
    
    return items


@router.get("/{certificate_id}", dependencies=[Depends(verify_api_key)])
async def get_certificate(certificate_id: str) -> dict:
    """Retrieve a specific certificate by ID."""
    cert = await certificate_service.get_certificate(certificate_id)
    
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")
    
    return cert


@router.put("/{certificate_id}/revoke", status_code=200, dependencies=[Depends(verify_api_key)])
async def revoke_certificate(
    certificate_id: str,
    reason: str = Query(...),
    revoked_by: str = Query(...)
) -> dict:
    """Revoke a certificate."""
    success = await certificate_service.revoke_certificate(certificate_id, reason, revoked_by)
    
    if not success:
        raise HTTPException(status_code=404, detail="Certificate not found")
    
    return {"message": "Certificate revoked successfully", "certificate_id": certificate_id}


@router.get("/{certificate_id}/qrcode", dependencies=[Depends(verify_api_key)])
async def get_qrcode(certificate_id: str) -> Response:
    """Return the QR code for a certificate as a PNG image."""
    cert = await certificate_service.get_certificate(certificate_id)
    
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")
    
    # Get the QR code URL from the certificate
    qr_url = cert["qr"]["url"]
    
    # Generate QR code as PNG
    qr_png_bytes = base64.b64decode(generate_qr_base64(qr_url))
    
    return Response(content=qr_png_bytes, media_type="image/png")
