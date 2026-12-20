from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator
import pytz


class UserSignup(BaseModel):
    email: EmailStr
    password: str
    leetcode_username: str
    timezone: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value.strip()) < 6:
            raise ValueError("Password must be at least 6 characters")
        return value

    @field_validator("leetcode_username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("LeetCode username is required")
        return cleaned

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        cleaned = value.strip()
        if cleaned not in pytz.all_timezones_set:
            raise ValueError("Invalid timezone")
        return cleaned


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class DashboardResponse(BaseModel):
    email: str
    today_status: str
    last_submission_date: Optional[str]
    reminder_sent: bool


class SupportQueryCreate(BaseModel):
    name: str
    email: EmailStr
    message: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str
    new_password: str
