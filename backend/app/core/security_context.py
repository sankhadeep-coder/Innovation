from dataclasses import dataclass
from typing import Optional, List
from sqlalchemy.orm import Session
from backend.app.database.models import User

class SecurityContextError(Exception):
    """Raised when an operation attempts to run without authenticated security context."""
    pass

class UnauthorizedOperationError(SecurityContextError):
    """Raised when the security context lacks the required role or permissions."""
    pass

@dataclass
class SecurityContext:
    user_id: str
    username: str
    role: str
    ip_address: Optional[str] = None
    session_token: Optional[str] = None

    def validate_roles(self, allowed_roles: List[str]):
        if self.role not in allowed_roles:
            raise UnauthorizedOperationError(
                f"Unauthorized: Role '{self.role}' is not in required roles {allowed_roles}"
            )

    @classmethod
    def from_user(cls, user: User, ip_address: Optional[str] = None, session_token: Optional[str] = None) -> "SecurityContext":
        if not user:
            raise SecurityContextError("Cannot construct SecurityContext from None user")
        return cls(
            user_id=user.id,
            username=user.username,
            role=user.role,
            ip_address=ip_address,
            session_token=session_token
        )

    @classmethod
    def system_internal(cls, db: Session, reason: str = "Automated System Task") -> "SecurityContext":
        """
        Creates an explicit, auditable security context for automated internal processes.
        Must resolve to a valid registered system/admin user in the database.
        """
        admin_user = db.query(User).filter(User.role == "ADMIN").first()
        if not admin_user:
            raise SecurityContextError("Cannot initialize system security context: No admin user in database.")
        return cls(
            user_id=admin_user.id,
            username=f"{admin_user.username}:system",
            role=admin_user.role,
            ip_address="127.0.0.1 (internal)",
            session_token=f"internal-exec:{reason}"
        )
