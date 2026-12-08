"""Authentication, session management, and password reset endpoints."""
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_reset_token,
    get_current_user,
    hash_password,
    hash_token,
    log_audit,
    rate_limit,
    verify_password,
)
from app.database.session import get_db
from app.models.entities import Student, Teacher, User
from app.schemas.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    ResetPasswordRequest,
    UserProfile,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _build_user_profile(db: Session, user: User) -> UserProfile:
    teacher_id = None
    student_id = None
    dept_name = None

    if user.role == "TEACHER":
        t = db.query(Teacher).filter(Teacher.user_id == user.id).first()
        if t:
            teacher_id = t.id
            dept_name = t.department.name if t.department else None
    elif user.role == "STUDENT":
        s = db.query(Student).filter(Student.user_id == user.id).first()
        if s:
            student_id = s.id
            dept_name = s.department.name if s.department else None

    return UserProfile(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        teacher_id=teacher_id,
        student_id=student_id,
        department_name=dept_name,
    )


@router.post(
    "/login",
    response_model=LoginResponse,
    dependencies=[Depends(rate_limit("auth_login", max_requests=25, window_seconds=60))],
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        log_audit(
            db,
            action="LOGIN_FAILED",
            resource_type="USER",
            details={"email": payload.email},
            request=request,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact your administrator.",
        )

    token = create_access_token(user_id=user.id, role=user.role, email=user.email)
    user.last_login_at = datetime.now(timezone.utc)
    log_audit(db, action="LOGIN_SUCCESS", resource_type="USER", user_id=user.id, resource_id=user.id, request=request)
    db.commit()

    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.APP_ENV == "production",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )

    return LoginResponse(access_token=token, user=_build_user_profile(db, user))


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.delete_cookie(settings.COOKIE_NAME)
    log_audit(db, action="LOGOUT", resource_type="USER", user_id=current_user.id, resource_id=current_user.id, request=request)
    db.commit()
    return {"message": "Signed out successfully."}


@router.get("/me", response_model=UserProfile)
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _build_user_profile(db, current_user)


@router.post(
    "/forgot-password",
    dependencies=[Depends(rate_limit("auth_forgot", max_requests=10, window_seconds=60))],
)
def forgot_password(payload: ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    """Initiate password reset flow without leaking whether an account exists."""
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    dev_token = None
    if user and user.is_active:
        raw_token = generate_reset_token()
        user.reset_token_hash = hash_token(raw_token)
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        log_audit(db, action="PASSWORD_RESET_REQUEST", resource_type="USER", user_id=user.id, resource_id=user.id, request=request)
        db.commit()
        if settings.APP_ENV != "production":
            dev_token = raw_token

    resp = {
        "message": "If an account exists for that email, password reset instructions have been issued."
    }
    if dev_token is not None:
        resp["dev_reset_token"] = dev_token
    return resp


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)):
    token_digest = hash_token(payload.token)
    user = db.query(User).filter(User.reset_token_hash == token_digest).first()
    if not user or not user.reset_token_expires_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")

    exp = user.reset_token_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user.password_hash = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    log_audit(db, action="PASSWORD_RESET_COMPLETE", resource_type="USER", user_id=user.id, resource_id=user.id, request=request)
    db.commit()
    return {"message": "Password updated successfully. You may now sign in."}
