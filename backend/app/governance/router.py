from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.database.models import AuditLog, User, Investigation, Evidence, Detection, Track, Event
from backend.app.auth.dependencies import require_roles
from backend.app.core.config import settings

router = APIRouter(prefix="/governance", tags=["governance"])

class AuditLogResponse(BaseModel):
    id: str
    user_id: str
    investigation_id: Optional[str]
    action: str
    resource_accessed: str
    details: Optional[str]
    ip_address: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True

@router.get("/audit-logs", response_model=List[AuditLogResponse])
def get_audit_logs(
    limit: int = Query(100, ge=1, le=500),
    action_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN", "INVESTIGATOR"])),
):
    query = db.query(AuditLog)
    if action_filter:
        query = query.filter(AuditLog.action == action_filter)
    logs = query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
    return logs

@router.post("/retention/cleanup")
def run_retention_cleanup(
    days: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["ADMIN"])),
):
    retention_days = days or settings.DATA_RETENTION_DAYS
    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)

    old_investigations = db.query(Investigation).filter(Investigation.created_at < cutoff_date).all()
    deleted_count = len(old_investigations)
    for inv in old_investigations:
        db.delete(inv)
    
    db.commit()

    return {
        "status": "success",
        "retention_days": retention_days,
        "cutoff_date": cutoff_date.isoformat(),
        "cleaned_investigations": deleted_count,
    }
