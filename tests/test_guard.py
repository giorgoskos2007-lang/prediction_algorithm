import copy
from math import exp, log
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from the_eye import guard, history, training


class GuardTests(unittest.TestCase):
    def test_hand_calculation_and_state(self):
        model = guard.Guard()
        with self.assertRaises(ValueError):
            model.update(1)
        with self.assertRaises(ValueError):
            model.predict(float("nan"), 1)
        self.assertAlmostEqual(model.predict(0, 1), 0.5)
        with self.assertRaises(ValueError):
            model.predict(0, 1)
        model.update(1)
        self.assertAlmostEqual(model.predict(0, 1), 0.5+log((1+exp(-4))/(2*exp(-2)))/4)

    def test_agreement_and_extremes(self):
        for p in (0., 0.1, 0.5, 0.9, 1.):
            self.assertAlmostEqual(guard.Guard().predict(p, p), p)
        bits = "0"*1000+"1"*2000
        predictions = guard.combine([1]*3000, [0]*3000, bits)
        self.assertLessEqual(training.brier(predictions, bits)*3000, 1000+log(2)/2+1e-9)
        self.assertEqual(predictions[-1], 1)
        with self.assertRaises(ValueError):
            guard.combine([1], [], "0")

    def test_no_lookahead(self):
        a, b = [0.8]*30, [0.25]*30
        ref = guard.combine(a, b, "1"*30)
        for t in range(30):
            changed = guard.combine(a, b, "1"*t+"0"*(30-t))
            self.assertEqual(ref[:t+1], changed[:t+1])

    def test_read_only(self):
        with TemporaryDirectory() as folder:
            db = Path(folder)/"db"
            plan = training.Plan(100, 2, 103)
            run = history.run_exam(db, plan, ["noise","rare"])
            record = history.load(db, run)
            original = copy.deepcopy(record)
            report = guard.analyze(record)
            self.assertEqual(original, record)
            self.assertEqual(len(report["trials"]), 4)
            self.assertLessEqual(report["largest_excess"], report["bound"])
            self.assertEqual(report["overall"]["current"]["brier"]["gain"]["count"], 2)
            with self.assertRaises(ValueError):
                guard.analyze(history.load(db, history.run(db, plan)))
