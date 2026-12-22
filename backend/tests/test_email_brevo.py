from datetime import datetime, timedelta
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

import pytz
import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from app.core.security import hash_password, verify_password
from app.db.database import Base
from app.models.models import PasswordResetCode, User
from app.schemas.schemas import UserSignup
from app.services.email_utils import BREVO_API_URL, send_email
from app.services.scheduler import REMINDER_BODY, check_users


class _FakeDatetime(datetime):
    """Fixed UTC datetime so local time in Asia/Kolkata (+05:30) is 21:00 (after 20:00)."""

    @classmethod
    def now(cls, tz=None):
        fixed_utc = datetime(2026, 12, 20, 15, 30, 0, tzinfo=pytz.utc)
        if tz is None:
            return fixed_utc.replace(tzinfo=None)
        return fixed_utc.astimezone(tz)

    @classmethod
    def utcnow(cls):
        return datetime(2026, 12, 20, 15, 30, 0)


class BrevoEmailAndLoggingTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.db = self.Session()

        self.user = User(
            email="private.user@example.com",
            password=hash_password("secret123"),
            leetcode_username="dev_lc",
            timezone="Asia/Kolkata",
        )
        self.db.add(self.user)
        self.db.commit()
        self.db.refresh(self.user)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_send_email_success_via_brevo_and_no_pii_in_logs(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 201
        mock_resp.json.return_value = {"messageId": "<msg-123@brevo.com>"}

        with patch.dict(
            os.environ,
            {
                "BREVO_API_KEY": "xkeysib-secret-test-key",
                "BREVO_SENDER_EMAIL": "sender@streakforge.example",
                "BREVO_SENDER_NAME": "StreakForge",
            },
        ), patch("app.services.email_utils.requests.post", return_value=mock_resp) as mock_post:
            with self.assertLogs("app.services.email_utils", level="INFO") as logs:
                result = send_email(
                    to_email="private.user@example.com",
                    subject="StreakForge Password Reset Code",
                    body="Code: 123456",
                )

        self.assertEqual(result, {"success": True, "message_id": "<msg-123@brevo.com>"})
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], BREVO_API_URL)
        self.assertEqual(kwargs["headers"]["api-key"], "xkeysib-secret-test-key")
        self.assertEqual(
            kwargs["json"]["sender"],
            {"email": "sender@streakforge.example", "name": "StreakForge"},
        )
        self.assertEqual(kwargs["json"]["to"], [{"email": "private.user@example.com"}])
        self.assertEqual(kwargs["timeout"], 15)

        joined_logs = "\n".join(logs.output)
        self.assertIn("private.user@example.com", joined_logs)
        self.assertNotIn("xkeysib-secret-test-key", joined_logs)
        self.assertNotIn("123456", joined_logs)

    def test_invalid_api_key_handling(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 401

        with patch.dict(
            os.environ,
            {
                "BREVO_API_KEY": "bad_brevo_key",
                "BREVO_SENDER_EMAIL": "sender@streakforge.example",
            },
        ), patch("app.services.email_utils.requests.post", return_value=mock_resp):
            with self.assertLogs("app.services.email_utils", level="ERROR") as logs:
                with self.assertRaises(RuntimeError) as ctx:
                    send_email("private.user@example.com", "Test", "Body")

        self.assertIn("HTTP 401", str(ctx.exception))
        joined_logs = "\n".join(logs.output)
        self.assertNotIn("bad_brevo_key", joined_logs)
        self.assertNotIn("private.user@example.com", joined_logs)

    def test_network_timeout_handling(self):
        with patch.dict(
            os.environ,
            {
                "BREVO_API_KEY": "xkeysib-secret-test-key",
                "BREVO_SENDER_EMAIL": "sender@streakforge.example",
            },
        ), patch(
            "app.services.email_utils.requests.post",
            side_effect=requests.Timeout("timed out"),
        ):
            with self.assertLogs("app.services.email_utils", level="ERROR") as logs:
                with self.assertRaises(RuntimeError) as ctx:
                    send_email("private.user@example.com", "Test", "Body")

        self.assertIn("Timeout", str(ctx.exception))
        self.assertNotIn("private.user@example.com", "\n".join(logs.output))

    def test_scheduler_sends_reminder_once_and_logs_without_pii(self):
        with patch("app.services.scheduler.SessionLocal", return_value=self.db), patch.object(
            self.db, "close"
        ), patch("app.services.scheduler.datetime", _FakeDatetime), patch(
            "app.services.scheduler.has_submitted_today", return_value=False
        ), patch(
            "app.services.scheduler.send_email", return_value={"success": True, "message_id": "m1"}
        ) as mock_send:
            with self.assertLogs("app.services.scheduler", level="INFO") as logs:
                summary = check_users()
                self.db.refresh(self.user)
                self.assertIsNotNone(self.user.last_reminder_sent)
                self.assertEqual(summary, {"users_checked": 1, "sent": 1, "failed": 0})
                self.assertEqual(mock_send.call_count, 1)
                self.assertEqual(mock_send.call_args.kwargs["body"], REMINDER_BODY)

                # Second run on the same local day must not send a duplicate reminder
                summary2 = check_users()
                self.assertEqual(summary2, {"users_checked": 1, "sent": 0, "failed": 0})
                self.assertEqual(mock_send.call_count, 1)

        joined_logs = "\n".join(logs.output)
        self.assertIn("Scheduler check started (users=1)", joined_logs)
        self.assertNotIn("private.user@example.com", joined_logs)
        self.assertNotIn("dev_lc", joined_logs)

    def test_scheduler_does_not_mark_sent_when_brevo_fails(self):
        with patch("app.services.scheduler.SessionLocal", return_value=self.db), patch.object(
            self.db, "close"
        ), patch("app.services.scheduler.datetime", _FakeDatetime), patch(
            "app.services.scheduler.has_submitted_today", return_value=False
        ), patch(
            "app.services.scheduler.send_email", side_effect=RuntimeError("Brevo down")
        ):
            with self.assertLogs("app.services.scheduler", level="INFO") as logs:
                check_users()

        self.db.refresh(self.user)
        self.assertIsNone(self.user.last_reminder_sent)
        joined_logs = "\n".join(logs.output)
        self.assertIn("failed=1", joined_logs)
        self.assertNotIn("private.user@example.com", joined_logs)

    def test_signup_schema_without_timezone(self):
        payload = UserSignup(
            email="newuser@example.com",
            password="password123",
            leetcode_username="new_lc",
        )
        self.assertEqual(payload.leetcode_username, "new_lc")

    def test_password_reset_code_verification_and_update(self):
        reset_entry = PasswordResetCode(
            email=self.user.email,
            code="654321",
            expires_at=datetime.utcnow() + timedelta(minutes=10),
            used=0,
        )
        self.db.add(reset_entry)
        self.db.commit()

        found = (
            self.db.query(PasswordResetCode)
            .filter(
                PasswordResetCode.email == self.user.email,
                PasswordResetCode.code == "654321",
                PasswordResetCode.used == 0,
            )
            .first()
        )
        self.assertIsNotNone(found)
        self.assertLess(datetime.utcnow(), found.expires_at)

        self.user.password = hash_password("newpass123")
        found.used = 1
        self.db.commit()

        self.db.refresh(self.user)
        self.assertTrue(verify_password("newpass123", self.user.password))
        self.assertEqual(found.used, 1)


if __name__ == "__main__":
    unittest.main()
