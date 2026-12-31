import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from the_eye import history
from the_eye.training import (
    Plan, brier, evaluate, experiment, fit, forecast, select, simulate, summarize,
)


class TrainingTests(unittest.TestCase):
    def test_hand_calculations(self):
        self.assertEqual(fit("00101", 1), {"0": 2/3, "1": 0.0})
        self.assertEqual(fit("00101", 2), {"00": 1, "01": 0, "10": 1})
        self.assertEqual(forecast("0011", 2, 2, {"00": 1}), [1, 0.5])
        self.assertEqual(brier([0.25, 0.5], "01"), 0.15625)
        with self.assertRaises(ValueError):
            brier([0.5], "01")

    def test_invalid_inputs(self):
        for size, seeds, first in [(101, 2, 0), (0, 3, 0), (100, 1, 0), (100, 2, -1)]:
            with self.assertRaises(ValueError):
                Plan(size, seeds, first)
        with self.assertRaises(ValueError):
            evaluate("1x" * 50)

    def test_tie_break(self):
        candidates, selected = select("0" * 80, 60)
        self.assertEqual(candidates[1]["validation"], candidates[2]["validation"])
        self.assertEqual(selected, 1)

    def test_validation_does_not_change_fitted_tables(self):
        a, _ = select("01" * 40, 60)
        b, _ = select("01" * 30 + "1" * 20, 60)
        self.assertEqual([c["table"] for c in a], [c["table"] for c in b])

    def test_no_lookahead(self):
        bits = "01" * 50
        reference = evaluate(bits)
        self.assertEqual((reference["train_end"], reference["test_start"]), (60, 80))
        self.assertEqual(reference["forecasts"], [0, 1] * 10)
        for i in range(80, 100):
            changed = evaluate(bits[:i] + bits[i:].translate(str.maketrans("01", "10")))
            self.assertEqual(changed["selected"], reference["selected"])
            self.assertEqual(changed["candidates"], reference["candidates"])
            self.assertEqual(changed["forecasts"][:i-79], reference["forecasts"][:i-79])

    def test_signal_and_noise(self):
        trials = experiment(Plan(5000, 10, 100))
        signal = summarize([t for t in trials if t["scenario"] == "repeat"])
        noise = summarize([t for t in trials if t["scenario"] == "noise"])
        self.assertAlmostEqual(signal["brier"], 0.16, delta=0.02)
        self.assertAlmostEqual(noise["brier"], 0.25, delta=0.003)
        for result in (signal, noise):
            self.assertEqual(sum(row["count"] for row in result["calibration"]), 10000)
            self.assertEqual(sum(result["winners"].values()), 10)

    def test_calibration_endpoints_and_score_validation(self):
        trial = evaluate("01" * 50)
        bins = summarize([trial, trial])["calibration"]
        self.assertEqual([b["lower"] for b in bins], [0, 0.9])
        self.assertEqual([b["observed"] for b in bins], [0, 1])
        trial["forecasts"][0] = 1
        with self.assertRaises(ValueError):
            summarize([trial, trial])

    def test_separate_streams(self):
        self.assertNotEqual(simulate("noise", 100, 2), simulate("noise", 100, 3))
        self.assertEqual(simulate("repeat", 100, 2), simulate("repeat", 200, 2)[:100])


class HistoryTests(unittest.TestCase):
    def test_reopen_and_replay_after_unrelated_run(self):
        with TemporaryDirectory() as folder:
            db = Path(folder) / "history.sqlite3"
            plan = Plan(500, 3)
            original = history.run(db, plan)
            before = history.load(db, original)
            self.assertEqual(len(before["trials"]), 6)
            for t in before["trials"]:
                self.assertEqual(len(t["candidates"]), 3)
                actual = t["observations"][t["test_start"]:]
                self.assertEqual(brier(t["forecasts"], actual), t["brier"])
            later = Plan(500, 3, 7)
            history.run(db, later)
            replay = history.load(db, history.run(db, plan, original))
            self.assertEqual(replay["parent"], original)
            self.assertEqual(replay["trials"], before["trials"])
            self.assertEqual(history.load(db, original), before)
            with self.assertRaises(ValueError):
                history.run(db, later, original)
            self.assertEqual(len(history.list_runs(db)), 3)


if __name__ == "__main__":
    unittest.main()
