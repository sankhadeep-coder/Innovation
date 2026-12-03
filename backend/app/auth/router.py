from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from backend.app.database.session import get_db
from backend.app.database.models import User
from backend.app.auth.security import verify_password, get_password_hash, create_access_token
from backend.app.auth.schemas import UserCreate, UserResponse, Token, LoginRequest
from backend.app.auth.dependencies import get_current_user, require_roles
from backend.app.governance.audit import log_audit_event

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=UserResponse)
def register_user(
    user_in: UserCreate,
    db: Session = Depends(get_db),
    request: Request = None,
):
    existing_user = db.query(User).filter(User.username == user_in.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    # Only allow RESIDENT registration via public endpoint; ADMIN can create others
    role = user_in.role if user_in.role in ["RESIDENT", "INVESTIGATOR"] else "RESIDENT"

    user = User(
        username=user_in.username,
        hashed_password=get_password_hash(user_in.password),
        role=role,
        full_name=user_in.full_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db,
        user_id=user.id,
        action="USER_REGISTERED",
        resource_accessed=f"user:{user.id}",
        details=f"User registered with role {user.role}",
        request=request,
    )

    return user

@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
    request: Request = None,
):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = create_access_token(subject=user.id, role=user.role)

    log_audit_event(
        db=db,
        user_id=user.id,
        action="USER_LOGIN",
        resource_accessed="system:auth",
        details=f"User logged in successfully",
        request=request,
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "user_id": user.id,
        "username": user.username,
    }

@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user
