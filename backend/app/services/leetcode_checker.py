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
    id
    title
    titleSlug
    timestamp
    statusDisplay
  }
}
"""

QUESTION_DIFFICULTY_QUERY = """
query questionDifficulty($titleSlug: String!) {
  question(titleSlug: $titleSlug) {
    difficulty
  }
}
"""

_DIFFICULTY_CACHE: dict[str, Optional[str]] = {}


def _post_graphql(query: str, variables: dict) -> Optional[dict]:
    try:
        response = requests.post(
            LEETCODE_GRAPHQL_URL,
            json={"query": query, "variables": variables},
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
    except Exception as exc:
        logger.warning("LeetCode GraphQL request failed: %s", type(exc).__name__)
        return None

    if response.status_code != 200 or not response.text.strip():
        return None

    try:
        return response.json()
    except Exception:
        return None


def _fetch_recent_submissions(username: str) -> tuple[list[dict], bool]:
    """Return (submissions, ok) where ok indicates LeetCode responded cleanly."""
    payload = _post_graphql(RECENT_SUBMISSIONS_QUERY, {"username": username})
    if payload is None:
        return [], False
    submissions = payload.get("data", {}).get("recentSubmissionList")
    if submissions is None:
        return [], False
    return submissions, True


def fetch_question_difficulty(title_slug: str) -> Optional[str]:
    """Fetch and cache Easy/Medium/Hard difficulty for a LeetCode problem slug."""
    if not title_slug:
        return None
    if title_slug in _DIFFICULTY_CACHE:
        return _DIFFICULTY_CACHE[title_slug]

    payload = _post_graphql(QUESTION_DIFFICULTY_QUERY, {"titleSlug": title_slug})
    difficulty = None
    if payload:
        question = payload.get("data", {}).get("question") or {}
        raw = question.get("difficulty")
        if raw in ("Easy", "Medium", "Hard"):
            difficulty = raw

    _DIFFICULTY_CACHE[title_slug] = difficulty
    return difficulty


def _to_utc_datetime(timestamp_raw: str | int) -> Optional[datetime]:
    try:
        return datetime.fromtimestamp(int(timestamp_raw), tz=pytz.utc).replace(tzinfo=None)
    except Exception:
        return None


def _to_local_datetime(timestamp_raw: str | int, tz: pytz.BaseTzInfo) -> Optional[datetime]:
    try:
        return datetime.fromtimestamp(int(timestamp_raw), tz=pytz.utc).astimezone(tz)
    except Exception:
        return None


def fetch_recent_accepted_submissions(username: str) -> tuple[list[dict], bool]:
    """Return normalized accepted submissions from LeetCode's recentSubmissionList."""
    submissions, ok = _fetch_recent_submissions(username)
    if not ok:
        return [], False

    accepted = []
    for sub in submissions:
        if sub.get("statusDisplay") != "Accepted":
            continue
        utc_dt = _to_utc_datetime(sub.get("timestamp"))
        if utc_dt is None:
            continue

        title_slug = (sub.get("titleSlug") or "").strip()
        title = (sub.get("title") or title_slug or "Unknown Problem").strip()
        raw_id = sub.get("id")
        submission_id = str(raw_id).strip() if raw_id else f"{title_slug}:{int(sub['timestamp'])}"

        accepted.append(
            {
                "submission_id": submission_id,
                "title": title,
                "title_slug": title_slug,
                "submitted_at_utc": utc_dt,
            }
        )

    return accepted, True


def get_last_submission_date(username: str, timezone: str) -> Optional[datetime]:
    """Return the latest Accepted submission datetime in the user's local timezone."""
    tz = pytz.timezone(timezone)
    submissions, ok = _fetch_recent_submissions(username)
    if not ok:
        return None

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
