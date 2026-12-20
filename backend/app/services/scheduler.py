import logging
from datetime import datetime
from typing import Optional
from apscheduler.schedulers.background import BackgroundScheduler
import pytz

from app.db.database import SessionLocal
from app.models.models import User
from app.services.activity_sync import sync_user_activity
from app.services.email_utils import send_email
from app.services.leetcode_checker import has_submitted_today

REMINDER_START_HOUR = 20
REMINDER_JOB_ID = "streakforge_reminder_job"
logger = logging.getLogger(__name__)

_scheduler: Optional[BackgroundScheduler] = None

REMINDER_BODY = (
    "👋 Hi Coder, this is your StreakForge reminder!\n"
    "🔥 One problem a day keeps your momentum alive.\n"
    "🧠 Consistency beats intensity in coding success.\n"
    "✅ Solve at least one DSA problem today.\n"
    "⏳ If you skip today, your streak can break.\n"
    "💪 Show up now — even 20 minutes is enough.\n"
    "🏆 Small daily wins create big interview results.\n"
    "🚀 Keep going, you are building a strong future!\n\n"
    "—Hariprasad H\n"
    "StreakForge"
)


def check_users() -> None:
    sent_count = 0
    failed_count = 0

    read_db = SessionLocal()
    try:
        user_ids = [row[0] for row in read_db.query(User.id).all()]
    finally:
        read_db.close()

    logger.info("Scheduler check started (users=%d)", len(user_ids))

    for uid in user_ids:
        db = SessionLocal()
        try:
            user = db.query(User).filter(User.id == uid).first()
            if not user:
                continue

            # Sync recent accepted submissions without creating duplicates
            sync_user_activity(db, user, resolve_difficulty=True)
            # Release read/sync transaction before subsequent network calls
            db.commit()

            user_tz = pytz.timezone(user.timezone)
            now_local = datetime.now(user_tz)

            # Only remind after 8:00 PM (20:00) in the user's local timezone
            if now_local.hour < REMINDER_START_HOUR:
                continue

            if has_submitted_today(user.leetcode_username, user.timezone):
                continue

            # Send at most one reminder per local calendar day
            if user.last_reminder_sent:
                last_local = user.last_reminder_sent.replace(tzinfo=pytz.utc).astimezone(user_tz)
                if last_local.date() == now_local.date():
                    continue

            send_email(
                to_email=user.email,
                subject="🚀 LeetCode Reminder",
                body=REMINDER_BODY,
            )

            user.last_reminder_sent = datetime.utcnow()
            db.commit()
            sent_count += 1
        except Exception as user_error:
            db.rollback()
            failed_count += 1
            logger.error("Reminder delivery failed: %s", type(user_error).__name__)
        finally:
            db.close()

    logger.info("Scheduler check completed (sent=%d, failed=%d)", sent_count, failed_count)


def create_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="UTC")
    # Run at :00 and :30 UTC so every timezone (including +05:30) is checked promptly after 20:00 local
    scheduler.add_job(
        check_users,
        "cron",
        minute="0,30",
        id=REMINDER_JOB_ID,
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )
    return scheduler


def start_scheduler() -> BackgroundScheduler:
    """Start the singleton background scheduler if it is not already running."""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        return _scheduler

    _scheduler = create_scheduler()
    _scheduler.start()
    return _scheduler


def shutdown_scheduler() -> None:
    """Gracefully shut down the singleton background scheduler without blocking."""
    global _scheduler
    if _scheduler is not None:
        if _scheduler.running:
            _scheduler.shutdown(wait=False)
        _scheduler = None
