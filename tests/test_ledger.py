import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from the_eye.ledger import Ledger

CUT = "2024-01-01T00:00Z"
ISSUE = "2024-01-02T00:00Z"
TARGET = "2024-01-03T00:00Z"
LATE = "2024-01-04T00:00Z"
FIX = "2024-01-05T00:00Z"


class LedgerTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"test.sqlite3"

    def test_as_of_and_persistence(self):
        with Ledger(self.path, "replay") as db:
            key = db.issue("rain", CUT, TARGET, .75, .5, issued_at=ISSUE)
            self.assertEqual(db.settle(key, 1, recorded_at=LATE), 1)
            previous = db.summary()
            self.assertEqual(previous["gain"], .1875)
            self.assertEqual(db.settle(key, 0, recorded_at=FIX), 2)
        with Ledger(self.path, "replay") as db:
            self.assertEqual(db.records(CUT), [])
            self.assertEqual(db.summary(ISSUE)["pending"], 1)
            self.assertIsNone(db.summary(TARGET)["gain"])
            self.assertEqual(db.summary(LATE)["gain"], previous["gain"])
            self.assertEqual(db.summary(FIX)["gain"], -.3125)
            self.assertEqual(db.records(LATE)[0]["revision"], 1)
            self.assertEqual(db.records()[0]["revision"], 2)
            self.assertEqual(db.records()[0]["probability"], .75)
        with self.assertRaises(ValueError):
            Ledger(self.path)

    def test_live_clock(self):
        with Ledger(self.path) as db, patch("the_eye.ledger._now", return_value=ISSUE) as clock:
            with self.assertRaises(ValueError):
                db.issue("event", CUT, TARGET, .2, .5, issued_at=CUT)
            with self.assertRaises(ValueError):
                db.issue("event", CUT, ISSUE, .2, .5)
            with self.assertRaises(ValueError):
                db.issue("event", TARGET, FIX, .2, .5)
            key = db.issue("event", CUT, TARGET, .2, .5)
            with self.assertRaises(ValueError):
                db.settle(key, 1)
            with self.assertRaises(ValueError):
                db.settle(key, 1, recorded_at=TARGET)
            with self.assertRaises(ValueError):
                db.summary(FIX)
            clock.return_value = TARGET
            db.settle(key, 0)
            self.assertAlmostEqual(db.summary()["gain"], .21)

    def test_reject_bad_inputs_and_duplicates(self):
        with Ledger(self.path, "replay") as db:
            for stamp in (None, "2024-01-01", "2024-01-01T10:00", TARGET, FIX):
                with self.assertRaises(ValueError):
                    db.issue("a", CUT, TARGET, .2, .5, issued_at=stamp)
            for x in (True, float("nan"), 1.2, -.1):
                with self.assertRaises(ValueError):
                    db.issue("a", CUT, TARGET, .2, x, issued_at=ISSUE)
            a = db.issue("a", CUT, TARGET, .2, .5, issued_at=ISSUE)
            with self.assertRaises(ValueError):
                db.issue("a", CUT, "2024-01-03T02:00+02:00", .4, .6, issued_at=ISSUE)
            for key, y, stamp in [(a, 1, ISSUE), (a, True, FIX), (99, 0, FIX), (a, 0, None)]:
                with self.assertRaises(ValueError):
                    db.settle(key, y, recorded_at=stamp)
            db.settle(a, 0, recorded_at=LATE)
            for stamp in (TARGET, LATE):
                with self.assertRaises(ValueError):
                    db.settle(a, 1, recorded_at=stamp)
            self.assertEqual(db.summary()["count"], 1)

    def test_cli_matches_paired_forecasts(self):
        def invoke(*args):
            cmd = [sys.executable, "-m", "the_eye.ledger", self.path, "--mode", "replay", *args]
            return json.loads(subprocess.check_output(cmd))["result"]

        for event, p in (("x", ".75"), ("y", ".25"), ("z", ".5")):
            invoke("issue", event, CUT, TARGET, p, ".5", "--issued-at", ISSUE)
        invoke("settle", "1", "1", "--recorded-at", TARGET)
        invoke("settle", "2", "1", "--recorded-at", TARGET)
        result = invoke("summary", "--as-of", TARGET)
        self.assertEqual(result["mode"], "replay")
        self.assertEqual((result["count"], result["pending"]), (2, 1))
        self.assertEqual(result["brier"], .3125)
        self.assertEqual(result["gain"], -.0625)
