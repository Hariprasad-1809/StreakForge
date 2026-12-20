from datetime import date, datetime
import os
import sys
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from app.core.security import create_access_token, get_current_user, hash_password
from app.db.database import Base
from app.models.models import DailyActivity, SubmissionRecord, User
from app.services.activity_sync import sync_user_activity
from app.services.analytics_service import (
    build_analytics_overview,
    build_difficulty_analytics,
    build_heatmap_data,
    build_monthly_analytics,
    build_weekly_analytics,
    calculate_streaks,
)


class ActivityAndAnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        Session = sessionmaker(bind=self.engine)
        self.db = Session()

        self.user = User(
            email="coder@example.com",
            password=hash_password("secret123"),
            leetcode_username="coder_lc",
            timezone="Asia/Kolkata",
        )
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_duplicate_submission_prevention_and_daily_aggregation(self):
        mock_subs = [
            {
                "submission_id": "sub-101",
                "title": "Two Sum",
                "title_slug": "two-sum",
                "submitted_at_utc": datetime(2026, 12, 20, 10, 0, 0),
            },
            {
                "submission_id": "sub-102",
                "title": "3Sum",
                "title_slug": "3sum",
                "submitted_at_utc": datetime(2026, 12, 20, 11, 0, 0),
            },
        ]

        with patch(
            "app.services.activity_sync.fetch_recent_accepted_submissions",
            return_value=(mock_subs, True),
        ), patch(
            "app.services.activity_sync.fetch_question_difficulty",
            side_effect=["Easy", "Medium"],
        ):
            first = sync_user_activity(self.db, self.user)
            second = sync_user_activity(self.db, self.user)

        self.assertTrue(first["ok"])
        self.assertEqual(first["new_records"], 2)
        self.assertEqual(second["new_records"], 0)

        records = self.db.query(SubmissionRecord).filter_by(user_id=self.user.id).all()
        self.assertEqual(len(records), 2)

        daily = self.db.query(DailyActivity).filter_by(user_id=self.user.id).one()
        self.assertEqual(daily.activity_date, date(2026, 12, 20))
        self.assertEqual(daily.problem_count, 2)
        self.assertEqual(daily.easy_count, 1)
        self.assertEqual(daily.medium_count, 1)
        self.assertEqual(daily.hard_count, 0)

    def test_timezone_boundary_mapping(self):
        # 2026-12-20 20:00 UTC is 2026-12-21 01:30 in Asia/Kolkata (+05:30)
        mock_subs = [
            {
                "submission_id": "sub-tz-1",
                "title": "Valid Anagram",
                "title_slug": "valid-anagram",
                "submitted_at_utc": datetime(2026, 12, 20, 20, 0, 0),
            }
        ]
        with patch(
            "app.services.activity_sync.fetch_recent_accepted_submissions",
            return_value=(mock_subs, True),
        ), patch(
            "app.services.activity_sync.fetch_question_difficulty",
            return_value="Easy",
        ):
            sync_user_activity(self.db, self.user)

        daily = self.db.query(DailyActivity).filter_by(user_id=self.user.id).one()
        self.assertEqual(daily.activity_date, date(2026, 12, 21))

    def test_streak_calculations_solved_today_and_pending_today(self):
        today = date(2026, 12, 20)
        active = {date(2026, 12, 10), date(2026, 12, 11), date(2026, 12, 12), date(2026, 12, 18), date(2026, 12, 19)}

        # Not solved today, but solved yesterday & day before -> current=2, longest=3
        cur, lng, solved_today = calculate_streaks(active, today)
        self.assertEqual(cur, 2)
        self.assertEqual(lng, 3)
        self.assertFalse(solved_today)

        # Solved today -> current=3
        active.add(today)
        cur2, lng2, solved_today2 = calculate_streaks(active, today)
        self.assertEqual(cur2, 3)
        self.assertEqual(lng2, 3)
        self.assertTrue(solved_today2)

    def test_weekly_monthly_and_difficulty_analytics(self):
        rows = [
            DailyActivity(user_id=self.user.id, activity_date=date(2026, 12, 10), problem_count=1, easy_count=1),
            DailyActivity(user_id=self.user.id, activity_date=date(2026, 12, 18), problem_count=2, medium_count=2),
            DailyActivity(user_id=self.user.id, activity_date=date(2026, 12, 20), problem_count=3, easy_count=1, hard_count=2),
        ]
        self.db.add_all(rows)
        self.db.commit()

        overview = build_analytics_overview(self.db, self.user, period="30d")
        self.assertEqual(overview["total_problems_solved"], 6)
        self.assertEqual(overview["total_active_days"], 3)

        weekly = build_weekly_analytics(self.db, self.user, weeks=4)
        self.assertEqual(len(weekly["weeks"]), 4)
        self.assertEqual(sum(w["problems_solved"] for w in weekly["weeks"]), 6)

        monthly = build_monthly_analytics(self.db, self.user, months=3)
        self.assertEqual(len(monthly["months"]), 3)
        self.assertEqual(monthly["months"][-1]["problems_solved"], 6)

        diff = build_difficulty_analytics(self.db, self.user, period="30d")
        self.assertEqual(diff["easy"], 2)
        self.assertEqual(diff["medium"], 2)
        self.assertEqual(diff["hard"], 2)
        self.assertEqual(diff["total"], 6)

    def test_unavailable_historical_data_graceful_handling(self):
        with patch(
            "app.services.activity_sync.fetch_recent_accepted_submissions",
            return_value=([], False),
        ):
            status = sync_user_activity(self.db, self.user)

        self.assertFalse(status["ok"])
        self.assertIsNotNone(status["warning"])

        heatmap = build_heatmap_data(self.db, self.user, months=12, sync_status=status)
        self.assertEqual(heatmap["total_solved"], 0)
        self.assertEqual(len(heatmap["days"]), 365)
        self.assertEqual(heatmap["sync_warning"], status["warning"])

    def test_jwt_access_control(self):
        token = create_access_token({"sub": self.user.email})
        creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        resolved = get_current_user(credentials=creds, db=self.db)
        self.assertEqual(resolved.id, self.user.id)

        bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid.jwt.token")
        with self.assertRaises(HTTPException) as ctx:
            get_current_user(credentials=bad_creds, db=self.db)
        self.assertEqual(ctx.exception.status_code, 401)


    def test_timezone_boundary_ist_exact_cutoff(self):
        # 18:29:59 UTC is 23:59:59 IST (same day 2026-12-20)
        # 18:30:00 UTC is 00:00:00 IST (next day 2026-12-21)
        mock_subs = [
            {
                "submission_id": "sub-ist-before",
                "title": "Two Sum",
                "title_slug": "two-sum",
                "submitted_at_utc": datetime(2026, 12, 20, 18, 29, 59),
            },
            {
                "submission_id": "sub-ist-after",
                "title": "3Sum",
                "title_slug": "3sum",
                "submitted_at_utc": datetime(2026, 12, 20, 18, 30, 0),
            },
        ]
        with patch(
            "app.services.activity_sync.fetch_recent_accepted_submissions",
            return_value=(mock_subs, True),
        ), patch(
            "app.services.activity_sync.fetch_question_difficulty",
            return_value="Easy",
        ):
            sync_user_activity(self.db, self.user)

        rows = {
            r.activity_date: r.problem_count
            for r in self.db.query(DailyActivity).filter_by(user_id=self.user.id).all()
        }
        self.assertEqual(rows.get(date(2026, 12, 20)), 1)
        self.assertEqual(rows.get(date(2026, 12, 21)), 1)

    def test_heatmap_leap_year_and_data_status_and_totals(self):
        # Leap-year 12-month window ending 2024-12-20 must span 2023-12-21..2024-12-20 (366 days)
        leap_heatmap = build_heatmap_data(self.db, self.user, end_date=date(2024, 12, 20), months=12)
        self.assertEqual(leap_heatmap["start_date"], "2023-12-21")
        self.assertEqual(leap_heatmap["end_date"], "2024-12-20")
        self.assertEqual(len(leap_heatmap["days"]), 366)
        self.assertTrue(any(d["date"] == "2024-02-29" for d in leap_heatmap["days"]))

        # Record activity starting 2026-12-12 and verify data_status + summary totals
        self.db.add_all(
            [
                DailyActivity(user_id=self.user.id, activity_date=date(2026, 12, 12), problem_count=2, easy_count=2),
                DailyActivity(user_id=self.user.id, activity_date=date(2026, 12, 15), problem_count=3, medium_count=3),
            ]
        )
        self.db.commit()

        hm = build_heatmap_data(self.db, self.user, end_date=date(2026, 12, 20), months=12)
        self.assertEqual(hm["start_date"], "2025-12-21")
        self.assertEqual(hm["end_date"], "2026-12-20")
        self.assertEqual(len(hm["days"]), 365)
        self.assertEqual(hm["total_solved"], 5)
        self.assertEqual(hm["active_days"], 2)

        by_date = {d["date"]: d for d in hm["days"]}
        self.assertEqual(by_date["2026-12-11"]["data_status"], "unavailable")
        self.assertEqual(by_date["2026-12-12"]["data_status"], "recorded")
        self.assertEqual(by_date["2026-12-12"]["count"], 2)
        self.assertEqual(by_date["2026-12-13"]["data_status"], "recorded")
        self.assertEqual(by_date["2026-12-13"]["count"], 0)


if __name__ == "__main__":
    unittest.main()
