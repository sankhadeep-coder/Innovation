from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.database.models import Evidence, User
from backend.app.auth.dependencies import get_current_user, get_media_user
from backend.app.governance.audit import log_audit_event

router = APIRouter(prefix="/evidence", tags=["evidence"])

@router.get("/{evidence_id}/frame")
def get_evidence_frame(
    evidence_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_media_user),
    request: Request = None,
):
    evidence = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not evidence or not Path(evidence.frame_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence frame not found")

    log_audit_event(
        db=db,
        user_id=current_user.id,
        investigation_id=evidence.investigation_id,
        action="VIEW_EVIDENCE_KEYFRAME",
        resource_accessed=f"evidence:{evidence.id}:frame",
        details=f"Viewed evidence frame #{evidence.frame_number} at timestamp {evidence.timestamp}s",
        request=request,
    )

    return FileResponse(evidence.frame_path, media_type="image/jpeg")

@router.get("/{evidence_id}/clip")
def get_evidence_clip(
    evidence_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_media_user),
    request: Request = None,
):
    evidence = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not evidence or not evidence.clip_path or not Path(evidence.clip_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Evidence clip not found")

    log_audit_event(
        db=db,
        user_id=current_user.id,
        investigation_id=evidence.investigation_id,
        action="VIEW_EVIDENCE_CLIP",
        resource_accessed=f"evidence:{evidence.id}:clip",
        details=f"Viewed evidence clip at timestamp {evidence.timestamp}s",
        request=request,
    )

    return FileResponse(evidence.clip_path, media_type="video/mp4")
