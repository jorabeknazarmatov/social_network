from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.base import as_aware_utc
from app.db.session import get_db
from app.models import EmailVerificationToken, User
from app.schemas.auth import LoginRequest, Token, VerificationOut
from app.schemas.user import UserCreate, UserOut
from app.services.verification import create_verification_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    existing = db.scalar(
        select(User).where(
            or_(User.email == payload.email, User.username == payload.username)
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email or username already exists",
        )

    user = User(
        email=payload.email,
        username=payload.username,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        is_verified=False,
    )
    db.add(user)
    db.flush()
    # Issue a verification token at registration time.
    create_verification_token(db, user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> Token:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password"
        )
    token = create_access_token(subject=str(user.id))
    return Token(access_token=token)


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post("/request-verification", response_model=VerificationOut)
def request_verification(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> VerificationOut:
    if current_user.is_verified:
        return VerificationOut(detail="User is already verified")
    token = create_verification_token(db, current_user)
    db.commit()
    # No real SMTP: token is returned so it can be used against /auth/verify-email.
    return VerificationOut(detail="Verification token generated", verification_token=token.token)


@router.get("/verify-email", response_model=VerificationOut)
def verify_email(
    token: str = Query(..., description="Email verification token"),
    db: Session = Depends(get_db),
) -> VerificationOut:
    record = db.scalar(
        select(EmailVerificationToken).where(EmailVerificationToken.token == token)
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification token"
        )
    if as_aware_utc(record.expires_at) < datetime.now(UTC):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Verification token has expired"
        )

    user = db.get(User, record.user_id)
    user.is_verified = True
    # One-time token: drop all tokens for this user after successful verification.
    for t in list(user.verification_tokens):
        db.delete(t)
    db.commit()
    return VerificationOut(detail="Email verified successfully")
