from typing import Optional
from sqlalchemy.orm import Session
from fastapi import Request
from backend.app.database.models import AuditLog

def log_audit_event(
    db: Session,
    user_id: str,
    action: str,
    resource_accessed: str,
    investigation_id: Optional[str] = None,
    details: Optional[str] = None,
    request: Optional[Request] = None,
) -> AuditLog:
    """
    Mandatory audit log recorder:
    Records any access to raw CCTV footage, evidence keyframes, investigation searches,
    or report views to maintain strict chain-of-custody and governance compliance.
    """
    ip_address = None
    if request:
        client_host = request.client.host if request.client else None
        ip_address = request.headers.get("x-forwarded-for", client_host)

    audit_entry = AuditLog(
        user_id=user_id,
        investigation_id=investigation_id,
        action=action,
        resource_accessed=resource_accessed,
        details=details,
        ip_address=ip_address,
    )
    db.add(audit_entry)
    db.commit()
    db.refresh(audit_entry)
    return audit_entry
