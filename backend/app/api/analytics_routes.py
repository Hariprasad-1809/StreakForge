from datetime import date
from typing import Literal, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.database import get_db
from app.models.models import User
from app.services.activity_sync import sync_user_activity
from app.services.analytics_service import (
    build_analytics_overview,
    build_difficulty_analytics,
    build_heatmap_data,
    build_monthly_analytics,
    build_weekly_analytics,
)

analytics_router = APIRouter(tags=["Activity & Analytics"])


@analytics_router.get("/activity/heatmap")
def get_activity_heatmap(
    months: int = Query(12, ge=1, le=12),
    end_date: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sync_status = sync_user_activity(db, current_user)
    return build_heatmap_data(
        db=db,
        user=current_user,
        end_date=end_date,
        months=months,
        sync_status=sync_status,
    )


@analytics_router.get("/analytics/overview")
def get_analytics_overview(
    period: Literal["30d", "90d", "365d", "all"] = Query("30d"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sync_status = sync_user_activity(db, current_user)
    return build_analytics_overview(
        db=db,
        user=current_user,
        period=period,
        sync_status=sync_status,
    )


@analytics_router.get("/analytics/weekly")
def get_weekly_analytics(
    weeks: int = Query(8, ge=1, le=52),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sync_user_activity(db, current_user)
    return build_weekly_analytics(db=db, user=current_user, weeks=weeks)


@analytics_router.get("/analytics/monthly")
def get_monthly_analytics(
    months: int = Query(6, ge=1, le=12),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sync_user_activity(db, current_user)
    return build_monthly_analytics(db=db, user=current_user, months=months)


@analytics_router.get("/analytics/difficulty")
def get_difficulty_analytics(
    period: Literal["30d", "90d", "365d", "all"] = Query("30d"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sync_user_activity(db, current_user)
    return build_difficulty_analytics(db=db, user=current_user, period=period)
