import logging
from datetime import datetime
from typing import Optional
from apscheduler.schedulers.background import BackgroundScheduler
import pytz

from app.core.config import DEFAULT_TIMEZONE
from app.db.database import SessionLocal
from app.models.models import User
from app.services.email_utils import send_email
from app.services.leetcode_checker import has_submitted_today

REMINDER_START_HOUR = 20
REMINDER_JOB_ID = "streakforge_reminder_job"
logger = logging.getLogger(__name__)

_scheduler: Optional[BackgroundScheduler] = None

REMINDER_BODY = (
    "Hi Coder,\n\n"
    "This is your daily StreakForge reminder.\n\n"
    "We noticed you haven't recorded an accepted LeetCode submission yet today. "
    "Solving even one problem keeps your daily consistency and interview readiness on track.\n\n"
    "Take 20 minutes to solve at least one problem before the day ends.\n\n"
    "Note: Please do not mark this email as spam — this is your scheduled daily coding reminder from StreakForge.\n\n"
    "Best regards,\n"
    "Hariprasad H\n"
    "StreakForge"
)


def check_users() -> dict:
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

            user_tz = pytz.timezone(DEFAULT_TIMEZONE)
            now_local = datetime.now(user_tz)

            # Only remind after 8:00 PM (20:00) in the configured timezone
            if now_local.hour < REMINDER_START_HOUR:
                continue

            if has_submitted_today(user.leetcode_username, DEFAULT_TIMEZONE):
                continue

            # Send at most one reminder per local calendar day
            if user.last_reminder_sent:
                last_local = user.last_reminder_sent.replace(tzinfo=pytz.utc).astimezone(user_tz)
                if last_local.date() == now_local.date():
                    continue

            send_email(
                to_email=user.email,
                subject="StreakForge — Daily LeetCode Reminder",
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
    return {"users_checked": len(user_ids), "sent": sent_count, "failed": failed_count}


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
