import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from the_eye import history, training
from the_eye.evidence import evidence


class EvidenceTests(unittest.TestCase):
    def test_strict_cutoff_overlaps_and_replay(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "db"
            plan = training.Plan(100, 2, 100)
            original = history.run(path, plan)
            history.replay(path, original)
            history.run(path, plan)
            history.run(path, training.Plan(100, 2, 102))
            reserved = history.run(path, training.Plan(200, 2, 101))
            with closing(history.connect(path)) as db, db:
                db.execute("UPDATE batches SET created='2025-01-01 00:00:00' WHERE id < 4")
                db.execute("UPDATE batches SET created='2025-02-01 00:00:00' WHERE id = 4")
            def retrieve():
                return list(evidence(path, reserved, "2025-02-01T00:00:00Z"))
            before = retrieve()
            self.assertEqual(len(before), 2)
            self.assertEqual({t["seed"] for t in before}, {100})
            self.assertEqual({t["run"] for t in before}, {original})
            history.run(path, training.Plan(100, 2, 104))
            self.assertEqual(retrieve(), before)
            history.replay(path, reserved)
            with self.assertRaises(ValueError):
                list(evidence(path, reserved, "2099-01-01T00:00:00Z"))

    def test_exclude_renamed_copy_without_reading_reserved_outcomes(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "db"
            plan = training.Plan(100, 2, 100)
            trials = training.experiment(plan)
            for t in trials:
                t["scenario"] = "alias"
            history.save(path, history.protocol(plan), trials, None)
            reserved = history.run(path, plan)
            with closing(history.connect(path)) as db, db:
                db.execute("UPDATE batches SET created='2025-01-01 00:00:00' WHERE id = 1")
            self.assertEqual(list(evidence(path, reserved, "2025-02-01T00:00:00Z")), [])
