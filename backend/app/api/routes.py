from datetime import datetime, timedelta
import logging
import random
import pytz
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.db.database import get_db
from app.models.models import DailyActivity, PasswordResetCode, SubmissionRecord, SupportQuery, User
from app.schemas.schemas import (
    DashboardResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    SupportQueryCreate,
    UserLogin,
    UserSignup,
)
from app.services.activity_sync import sync_user_activity
from app.services.email_utils import send_email
from app.services.leetcode_checker import get_last_submission_date

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/health")
def health():
    return {"status": "alive"}


@router.post("/signup")
def signup(user: UserSignup, db: Session = Depends(get_db)):
    email = user.email.lower().strip()
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        email=email,
        password=hash_password(user.password),
        leetcode_username=user.leetcode_username.strip(),
        timezone=user.timezone.strip(),
    )
    db.add(new_user)
    db.commit()

    return {"message": "User created successfully"}


@router.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    email = user.email.lower().strip()
    db_user = db.query(User).filter(User.email == email).first()

    if not db_user or not verify_password(user.password, db_user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token({"sub": db_user.email})
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me")
def read_users_me(current_user: User = Depends(get_current_user)):
    return {
        "email": current_user.email,
        "leetcode_username": current_user.leetcode_username,
        "timezone": current_user.timezone,
    }


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sync_user_activity(db, current_user)
    tz = pytz.timezone(current_user.timezone)
    now_local = datetime.now(tz)

    last_submission = get_last_submission_date(
        current_user.leetcode_username,
        current_user.timezone,
    )

    solved_today = False
    last_submission_display = None

    if last_submission:
        solved_today = last_submission.date() == now_local.date()
        last_submission_display = last_submission.strftime("%d %b %Y, %I:%M %p %Z")

    reminder_sent_today = False
    if current_user.last_reminder_sent:
        last_sent_local = current_user.last_reminder_sent.replace(tzinfo=pytz.utc).astimezone(tz)
        reminder_sent_today = last_sent_local.date() == now_local.date()

    return {
        "email": current_user.email,
        "today_status": "Completed ✅" if solved_today else "Not Completed ❌",
        "last_submission_date": last_submission_display,
        "reminder_sent": reminder_sent_today,
    }


@router.post("/support-query")
def create_support_query(payload: SupportQueryCreate, db: Session = Depends(get_db)):
    support_query = SupportQuery(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        message=payload.message.strip(),
    )
    db.add(support_query)
    db.commit()
    return {"message": "Support query submitted successfully"}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()

    if not user:
        return {"message": "If this email exists, a reset code has been sent"}

    # Invalidate previous unused codes for this user
    db.query(PasswordResetCode).filter(
        PasswordResetCode.email == email,
        PasswordResetCode.used == 0,
    ).update({"used": 1})

    code = f"{random.randint(100000, 999999)}"
    expires_at = datetime.utcnow() + timedelta(minutes=10)

    reset_code = PasswordResetCode(
        email=email,
        code=code,
        expires_at=expires_at,
        used=0,
    )
    db.add(reset_code)
    db.commit()

    subject = "StreakForge Password Reset Code"
    body = (
        f"Hello,\n\n"
        f"Your StreakForge password reset code is: {code}\n"
        f"This code will expire in 10 minutes.\n\n"
        f"If you did not request this, please ignore this email.\n"
    )

    try:
        send_email(to_email=email, subject=subject, body=body)
    except Exception as exc:
        logger.error("Password reset email delivery failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Failed to send reset code email")

    return {"message": "Reset code sent to your email"}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    code = payload.code.strip()
    new_password = payload.new_password.strip()

    if len(new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    reset_entry = (
        db.query(PasswordResetCode)
        .filter(
            PasswordResetCode.email == email,
            PasswordResetCode.code == code,
            PasswordResetCode.used == 0,
        )
        .order_by(PasswordResetCode.created_at.desc())
        .first()
    )

    if not reset_entry:
        raise HTTPException(status_code=400, detail="Invalid reset code")

    if datetime.utcnow() > reset_entry.expires_at:
        raise HTTPException(status_code=400, detail="Reset code has expired")

    user.password = hash_password(new_password)
    reset_entry.used = 1
    db.commit()

    return {"message": "Password reset successful"}


@router.delete("/delete-account")
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    email = current_user.email.lower().strip()
    db.query(DailyActivity).filter(DailyActivity.user_id == current_user.id).delete()
    db.query(SubmissionRecord).filter(SubmissionRecord.user_id == current_user.id).delete()
    db.query(PasswordResetCode).filter(PasswordResetCode.email == email).delete()
    db.query(SupportQuery).filter(SupportQuery.email == email).delete()
    db.delete(current_user)
    db.commit()
    return {"message": "Account deleted permanently"}
