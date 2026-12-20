from datetime import date, datetime, timedelta
from typing import Optional
import pytz
from sqlalchemy.orm import Session

from app.models.models import DailyActivity, User


def _intensity_level(count: int) -> int:
    if count <= 0:
        return 0
    if count == 1:
        return 1
    if count <= 3:
        return 2
    if count <= 5:
        return 3
    return 4


def calculate_streaks(active_dates: set[date], today_local: date) -> tuple[int, int, bool]:
    """Return (current_streak, longest_streak, solved_today)."""
    solved_today = today_local in active_dates

    current_streak = 0
    cursor = today_local if solved_today else today_local - timedelta(days=1)
    while cursor in active_dates:
        current_streak += 1
        cursor -= timedelta(days=1)

    longest_streak = 0
    run = 0
    prev: Optional[date] = None
    for d in sorted(active_dates):
        if prev is not None and d == prev + timedelta(days=1):
            run += 1
        else:
            run = 1
        if run > longest_streak:
            longest_streak = run
        prev = d

    return current_streak, longest_streak, solved_today


def _resolve_period_bounds(
    period: str, today_local: date, earliest_date: Optional[date]
) -> tuple[date, int]:
    if period == "30d":
        days = 30
        return today_local - timedelta(days=days - 1), days
    if period == "90d":
        days = 90
        return today_local - timedelta(days=days - 1), days
    if period == "365d":
        days = 365
        return today_local - timedelta(days=days - 1), days

    # "all"
    if earliest_date is None or earliest_date > today_local:
        return today_local, 1
    days = (today_local - earliest_date).days + 1
    return earliest_date, max(1, days)


def _subtract_months(anchor: date, months: int) -> date:
    """Return the calendar date `months` before `anchor`, clamping day for shorter months/leap years."""
    year = anchor.year
    month = anchor.month - months
    while month <= 0:
        month += 12
        year -= 1
    # Clamp day (e.g. Feb 29 -> Feb 28 in non-leap year)
    import calendar
    max_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(anchor.day, max_day))


def build_heatmap_data(
    db: Session,
    user: User,
    end_date: Optional[date] = None,
    months: int = 12,
    sync_status: Optional[dict] = None,
) -> dict:
    tz = pytz.timezone(user.timezone)
    today_local = datetime.now(tz).date()
    resolved_end = end_date if end_date and end_date <= today_local else today_local

    clamped_months = max(1, min(months, 12))
    start_date = _subtract_months(resolved_end, clamped_months) + timedelta(days=1)

    rows = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.user_id == user.id,
            DailyActivity.activity_date >= start_date,
            DailyActivity.activity_date <= resolved_end,
        )
        .all()
    )
    by_date = {r.activity_date: r for r in rows}

    earliest_row = (
        db.query(DailyActivity.activity_date)
        .filter(DailyActivity.user_id == user.id, DailyActivity.problem_count > 0)
        .order_by(DailyActivity.activity_date.asc())
        .first()
    )
    earliest_recorded = earliest_row[0] if earliest_row else None

    days = []
    total_solved_in_range = 0
    active_days_in_range = 0

    cursor = start_date
    while cursor <= resolved_end:
        row = by_date.get(cursor)
        count = row.problem_count if row else 0
        has_history = earliest_recorded is not None and cursor >= earliest_recorded
        if count > 0:
            active_days_in_range += 1
            total_solved_in_range += count
        days.append(
            {
                "date": cursor.isoformat(),
                "count": count,
                "easy": row.easy_count if row else 0,
                "medium": row.medium_count if row else 0,
                "hard": row.hard_count if row else 0,
                "unknown": row.unknown_difficulty_count if row else 0,
                "completed": count > 0,
                "data_status": "recorded" if has_history else "unavailable",
                "level": _intensity_level(count),
            }
        )
        cursor += timedelta(days=1)

    return {
        "start_date": start_date.isoformat(),
        "end_date": resolved_end.isoformat(),
        "today_date": today_local.isoformat(),
        "timezone": user.timezone,
        "total_solved": total_solved_in_range,
        "active_days": active_days_in_range,
        "earliest_recorded_date": earliest_recorded.isoformat() if earliest_recorded else None,
        "can_go_forward": resolved_end < today_local,
        "sync_warning": sync_status.get("warning") if sync_status else None,
        "days": days,
    }


def build_analytics_overview(
    db: Session,
    user: User,
    period: str = "30d",
    sync_status: Optional[dict] = None,
) -> dict:
    tz = pytz.timezone(user.timezone)
    today_local = datetime.now(tz).date()

    all_rows = (
        db.query(DailyActivity)
        .filter(DailyActivity.user_id == user.id)
        .order_by(DailyActivity.activity_date.asc())
        .all()
    )
    active_rows = [r for r in all_rows if r.problem_count > 0]
    active_dates = {r.activity_date for r in active_rows}

    earliest_date = active_rows[0].activity_date if active_rows else None
    period_start, period_days = _resolve_period_bounds(period, today_local, earliest_date)

    period_rows = [r for r in active_rows if period_start <= r.activity_date <= today_local]

    total_problems_all_time = sum(r.problem_count for r in active_rows)
    total_problems_period = sum(r.problem_count for r in period_rows)
    active_days_period = len(period_rows)

    current_streak, longest_streak, solved_today = calculate_streaks(active_dates, today_local)

    current_week_start = today_local - timedelta(days=today_local.weekday())
    prev_week_start = current_week_start - timedelta(days=7)
    prev_week_end = current_week_start - timedelta(days=1)

    current_week_count = sum(
        r.problem_count for r in active_rows if current_week_start <= r.activity_date <= today_local
    )
    previous_week_count = sum(
        r.problem_count for r in active_rows if prev_week_start <= r.activity_date <= prev_week_end
    )
    week_delta = current_week_count - previous_week_count
    week_pct = (
        round((week_delta / previous_week_count) * 100, 1)
        if previous_week_count > 0
        else None
    )

    monthly_count = sum(
        r.problem_count
        for r in active_rows
        if r.activity_date.year == today_local.year and r.activity_date.month == today_local.month
    )

    weeks_in_period = period_days / 7.0
    avg_per_week = round(total_problems_period / weeks_in_period, 2) if weeks_in_period > 0 else 0.0
    consistency_pct = (
        round((active_days_period / period_days) * 100, 1)
        if period_days > 0 and active_rows
        else 0.0
    )

    easy = sum(r.easy_count for r in period_rows)
    medium = sum(r.medium_count for r in period_rows)
    hard = sum(r.hard_count for r in period_rows)
    unknown = sum(r.unknown_difficulty_count for r in period_rows)

    return {
        "period": period,
        "timezone": user.timezone,
        "today_date": today_local.isoformat(),
        "solved_today": solved_today,
        "total_problems_solved": total_problems_all_time,
        "period_problems_solved": total_problems_period,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "weekly_activity": current_week_count,
        "monthly_activity": monthly_count,
        "avg_problems_per_week": avg_per_week,
        "total_active_days": len(active_dates),
        "period_active_days": active_days_period,
        "consistency_percentage": consistency_pct,
        "week_comparison": {
            "current_week": current_week_count,
            "previous_week": previous_week_count,
            "delta": week_delta,
            "percent_change": week_pct,
        },
        "difficulty_distribution": {
            "easy": easy,
            "medium": medium,
            "hard": hard,
            "unknown": unknown,
            "total": easy + medium + hard + unknown,
        },
        "data_availability": {
            "has_records": len(active_rows) > 0,
            "earliest_recorded_date": earliest_date.isoformat() if earliest_date else None,
            "is_partial_history": True,
            "sync_warning": sync_status.get("warning") if sync_status else None,
            "note": (
                "LeetCode's public API only exposes recent submissions; StreakForge "
                "accumulates your full history from the date tracking starts."
            ),
        },
    }


def build_weekly_analytics(db: Session, user: User, weeks: int = 8) -> dict:
    tz = pytz.timezone(user.timezone)
    today_local = datetime.now(tz).date()
    current_week_start = today_local - timedelta(days=today_local.weekday())
    first_week_start = current_week_start - timedelta(weeks=weeks - 1)

    rows = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.user_id == user.id,
            DailyActivity.activity_date >= first_week_start,
            DailyActivity.activity_date <= today_local,
            DailyActivity.problem_count > 0,
        )
        .all()
    )

    buckets = []
    for i in range(weeks):
        w_start = first_week_start + timedelta(weeks=i)
        w_end = min(w_start + timedelta(days=6), today_local)
        w_rows = [r for r in rows if w_start <= r.activity_date <= w_end]
        buckets.append(
            {
                "week_start": w_start.isoformat(),
                "week_end": w_end.isoformat(),
                "label": w_start.strftime("%d %b"),
                "problems_solved": sum(r.problem_count for r in w_rows),
                "active_days": len(w_rows),
            }
        )

    return {"timezone": user.timezone, "weeks": buckets}


def build_monthly_analytics(db: Session, user: User, months: int = 6) -> dict:
    tz = pytz.timezone(user.timezone)
    today_local = datetime.now(tz).date()

    # Build ordered list of (year, month) for the last `months` months
    ym_list: list[tuple[int, int]] = []
    year, month = today_local.year, today_local.month
    for _ in range(months):
        ym_list.append((year, month))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    ym_list.reverse()

    first_year, first_month = ym_list[0]
    start_date = date(first_year, first_month, 1)

    rows = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.user_id == user.id,
            DailyActivity.activity_date >= start_date,
            DailyActivity.activity_date <= today_local,
            DailyActivity.problem_count > 0,
        )
        .all()
    )

    buckets = []
    for y, m in ym_list:
        m_rows = [r for r in rows if r.activity_date.year == y and r.activity_date.month == m]
        month_date = date(y, m, 1)
        buckets.append(
            {
                "month": month_date.strftime("%Y-%m"),
                "label": month_date.strftime("%b %Y"),
                "problems_solved": sum(r.problem_count for r in m_rows),
                "active_days": len(m_rows),
            }
        )

    return {"timezone": user.timezone, "months": buckets}


def build_difficulty_analytics(db: Session, user: User, period: str = "30d") -> dict:
    tz = pytz.timezone(user.timezone)
    today_local = datetime.now(tz).date()

    earliest_row = (
        db.query(DailyActivity.activity_date)
        .filter(DailyActivity.user_id == user.id, DailyActivity.problem_count > 0)
        .order_by(DailyActivity.activity_date.asc())
        .first()
    )
    earliest_date = earliest_row[0] if earliest_row else None
    period_start, _ = _resolve_period_bounds(period, today_local, earliest_date)

    rows = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.user_id == user.id,
            DailyActivity.activity_date >= period_start,
            DailyActivity.activity_date <= today_local,
            DailyActivity.problem_count > 0,
        )
        .all()
    )

    easy = sum(r.easy_count for r in rows)
    medium = sum(r.medium_count for r in rows)
    hard = sum(r.hard_count for r in rows)
    unknown = sum(r.unknown_difficulty_count for r in rows)
    total = easy + medium + hard + unknown

    return {
        "period": period,
        "easy": easy,
        "medium": medium,
        "hard": hard,
        "unknown": unknown,
        "total": total,
    }
