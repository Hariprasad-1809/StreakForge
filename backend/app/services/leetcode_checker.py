from datetime import datetime
import logging
from typing import Optional
import pytz
import requests

logger = logging.getLogger(__name__)

LEETCODE_GRAPHQL_URL = "https://leetcode.com/graphql"

RECENT_SUBMISSIONS_QUERY = """
query recentSubmissions($username: String!) {
  recentSubmissionList(username: $username) {
    timestamp
    statusDisplay
  }
}
"""


def _fetch_recent_submissions(username: str) -> list[dict]:
    try:
        response = requests.post(
            LEETCODE_GRAPHQL_URL,
            json={"query": RECENT_SUBMISSIONS_QUERY, "variables": {"username": username}},
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
    except Exception as exc:
        logger.warning("LeetCode GraphQL request failed: %s", type(exc).__name__)
        return []

    if response.status_code != 200 or not response.text.strip():
        return []

    try:
        data = response.json()
    except Exception:
        return []

    return data.get("data", {}).get("recentSubmissionList") or []


def _to_local_datetime(timestamp_raw: str | int, tz: pytz.BaseTzInfo) -> Optional[datetime]:
    try:
        return datetime.fromtimestamp(int(timestamp_raw), tz=pytz.utc).astimezone(tz)
    except Exception:
        return None


def get_last_submission_date(username: str, timezone: str) -> Optional[datetime]:
    """Return the latest Accepted submission datetime in the user's local timezone."""
    tz = pytz.timezone(timezone)
    submissions = _fetch_recent_submissions(username)

    for sub in submissions:
        if sub.get("statusDisplay") != "Accepted":
            continue
        local_dt = _to_local_datetime(sub.get("timestamp"), tz)
        if local_dt is not None:
            return local_dt

    return None


def has_submitted_today(leetcode_username: str, timezone: str) -> bool:
    """Return True if the user has at least one Accepted submission today in their timezone."""
    tz = pytz.timezone(timezone)
    today_local = datetime.now(tz).date()
    last_accepted = get_last_submission_date(leetcode_username, timezone)
    return bool(last_accepted and last_accepted.date() == today_local)
