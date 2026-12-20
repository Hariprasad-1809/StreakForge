import os
import sys
import time
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

from app.services.scheduler import (
    REMINDER_JOB_ID,
    shutdown_scheduler,
    start_scheduler,
)


class LifecyclePerformanceTests(unittest.TestCase):
    def tearDown(self):
        shutdown_scheduler()

    def test_scheduler_singleton_prevents_duplicate_instances_and_jobs(self):
        s1 = start_scheduler()
        s2 = start_scheduler()
        self.assertIs(s1, s2)
        self.assertTrue(s1.running)
        jobs = s1.get_jobs()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].id, REMINDER_JOB_ID)
        self.assertEqual(jobs[0].max_instances, 1)

    def test_repeated_start_and_graceful_shutdown_is_fast(self):
        t0 = time.perf_counter()
        for _ in range(3):
            s = start_scheduler()
            self.assertTrue(s.running)
            shutdown_scheduler()
            self.assertFalse(s.running)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        self.assertLess(elapsed_ms, 2000)


if __name__ == "__main__":
    unittest.main()
