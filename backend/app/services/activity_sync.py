from datetime import date, datetime
import pytz
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.models import DailyActivity, SubmissionRecord, User
from app.services.leetcode_checker import (
    fetch_question_difficulty,
    fetch_recent_accepted_submissions,
)


def _recompute_daily_activity(db: Session, user_id: int, activity_date: date) -> None:
    """Idempotently recompute DailyActivity for (user_id, activity_date) from SubmissionRecord."""
    records = (
        db.query(SubmissionRecord)
        .filter(
            SubmissionRecord.user_id == user_id,
            SubmissionRecord.activity_date == activity_date,
        )
        .all()
    )

    easy = sum(1 for r in records if r.difficulty == "Easy")
    medium = sum(1 for r in records if r.difficulty == "Medium")
    hard = sum(1 for r in records if r.difficulty == "Hard")
    unknown = sum(1 for r in records if r.difficulty not in ("Easy", "Medium", "Hard"))
    total = len(records)

    daily = (
        db.query(DailyActivity)
        .filter(
            DailyActivity.user_id == user_id,
            DailyActivity.activity_date == activity_date,
        )
        .first()
    )

    if daily is None:
        daily = DailyActivity(
            user_id=user_id,
            activity_date=activity_date,
            problem_count=total,
            easy_count=easy,
            medium_count=medium,
            hard_count=hard,
            unknown_difficulty_count=unknown,
        )
        db.add(daily)
    else:
        daily.problem_count = total
        daily.easy_count = easy
        daily.medium_count = medium
        daily.hard_count = hard
        daily.unknown_difficulty_count = unknown


def sync_user_activity(db: Session, user: User, resolve_difficulty: bool = True) -> dict:
    """Fetch recent accepted LeetCode submissions for a user and persist deduplicated records.

    Returns a status dict: {"ok": bool, "new_records": int, "warning": Optional[str]}.
    """
    accepted, ok = fetch_recent_accepted_submissions(user.leetcode_username)
    if not ok:
        return {
            "ok": False,
            "new_records": 0,
            "warning": "Could not reach LeetCode to sync recent submissions; showing stored history.",
        }

    if not accepted:
        return {"ok": True, "new_records": 0, "warning": None}

    tz = pytz.timezone(user.timezone)
    candidate_ids = [item["submission_id"] for item in accepted]
    existing_ids = {
        row[0]
        for row in db.query(SubmissionRecord.submission_id)
        .filter(
            SubmissionRecord.user_id == user.id,
            SubmissionRecord.submission_id.in_(candidate_ids),
        )
        .all()
    }

    touched_dates: set[date] = set()
    new_count = 0

    for item in accepted:
        if item["submission_id"] in existing_ids:
            continue

        local_dt = item["submitted_at_utc"].replace(tzinfo=pytz.utc).astimezone(tz)
        act_date = local_dt.date()
        difficulty = (
            fetch_question_difficulty(item["title_slug"]) if resolve_difficulty else None
        )

        record = SubmissionRecord(
            user_id=user.id,
            submission_id=item["submission_id"],
            title=item["title"],
            title_slug=item["title_slug"],
            difficulty=difficulty,
            submitted_at_utc=item["submitted_at_utc"],
            activity_date=act_date,
        )
        db.add(record)
        try:
            db.flush()
            existing_ids.add(item["submission_id"])
            touched_dates.add(act_date)
            new_count += 1
        except IntegrityError:
            db.rollback()

    for act_date in touched_dates:
        _recompute_daily_activity(db, user.id, act_date)

    if touched_dates:
        db.commit()

    return {"ok": True, "new_records": new_count, "warning": None}
