import json
from contextlib import redirect_stdout
from io import StringIO
from the_eye.__main__ import main
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from the_eye import aggregate, exam, history, school, training, worlds


class PracticeTests(unittest.TestCase):
    def test_posterior_floor_and_symmetric_blocks(self):
        initial = {"a": 0.5, "b": 0.5}
        self.assertEqual(school.fit_prior([dict(a=-1000, b=-1000)], initial), initial)
        result = school.fit_prior([dict(a=0, b=-1000)], initial)
        self.assertAlmostEqual(result["a"], 0.9)
        self.assertAlmostEqual(result["b"], 0.1)
        with self.assertRaises(ValueError):
            school.fit_prior([], initial)

    def test_selection_rules(self):
        rows = [dict(seed=i, default=dict(brier=0.25, log_loss=0.7),
                     learned=dict(brier=0.2, log_loss=0.6)) for i in range(3)]
        self.assertEqual(school.choose(rows)[0], "learned")
        rows[0]["learned"]["log_loss"] = 1.5
        self.assertEqual(school.choose(rows)[0], "default")
        p = school.load()
        self.assertTrue(set(p["train"]).isdisjoint(p["validation"]))
        self.assertEqual(len(set(worlds.SCENARIOS) - set(p["scenarios"])), 8)

    def test_observed_only(self):
        p = school.forecast("1"*20)
        self.assertGreater(p["probability"], 0.8)
        self.assertEqual(p["observations"], 20)
        with self.assertRaises(ValueError):
            school.forecast("012")


class ExamTests(unittest.TestCase):
    def test_future_changes_do_not_reach_current_prediction(self):
        bits = worlds.simulate("corrupted", 100, 103)[0]
        profile = school.load()
        ref = exam.forecast(bits, profile)
        self.assertEqual(ref["alternatives"]["previous"], aggregate.evaluate(bits)["forecasts"])
        self.assertEqual(ref["first_forecast"], school.forecast(bits[:80]))
        for i in range(80, 100):
            changed = bits[:i]+bits[i:].translate(str.maketrans("01", "10"))
            other = exam.forecast(changed, profile)
            self.assertEqual(other["forecasts"][:i-79], ref["forecasts"][:i-79])
            for k, v in ref["alternatives"].items():
                self.assertEqual(other["alternatives"][k][:i-79], v[:i-79])

    def test_changing_oracle_cannot_change_predictions(self):
        a = ("rare", 103, 100, school.load())
        bits = "01"*50
        with patch.object(worlds, "simulate", return_value=(bits, [0.1]*100)):
            left = exam._trial(a)
        with patch.object(worlds, "simulate", return_value=(bits, [0.8]*100)):
            right = exam._trial(a)
        self.assertEqual(left["forecasts"], right["forecasts"])
        self.assertEqual(left["alternatives"], right["alternatives"])
        self.assertNotEqual(left["metrics"], right["metrics"])

    def test_overlap_and_corruption(self):
        for seed in (1999, 2000, 2111):
            with self.assertRaises(ValueError):
                exam.specification(training.Plan(100, 2, seed), ["biased"])
        a = exam._trial(("noise", 101, 100, school.load()))
        with self.assertRaises(ValueError):
            exam.summarize([a, a])
        b = exam._trial(("noise", 102, 100, school.load()))
        b["metrics"]["previous"]["log_loss"] += 0.01
        with self.assertRaises(ValueError):
            exam.summarize([a, b])

    def test_cli_exam_report_and_summary(self):
        with TemporaryDirectory() as folder:
            cli = ["the_eye", "--db", str(Path(folder) / "db")]
            with patch("sys.argv", cli+["exam", "--scenario", "rare", "--seeds", "2",
                                         "--size", "100"]), redirect_stdout(StringIO()) as out:
                main()
            self.assertIn("Probability MSE", out.getvalue())
            with patch("sys.argv", cli+["summary", "1"]), redirect_stdout(StringIO()) as out:
                main()
            self.assertEqual(json.loads(out.getvalue())["results"]["rare"]["count"], 40)

    def test_history_and_paired_seeds(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "db"
            run = history.run_exam(path, training.Plan(100, 2, 101), ["rare", "irregular"])
            before = history.load(path, run)
            history.run(path, training.Plan(100, 2, 105))
            replay = history.load(path, history.replay(path, run))
            self.assertEqual(before["trials"], replay["trials"])
            report = history.summary(replay)
            self.assertEqual(set(report["overview"]["groups"]), {"practice", "transfer"})
            self.assertEqual(report["overview"]["overall"]["rate"]["brier"]["gain"]["count"], 2)
            self.assertEqual(sum(r["count"] for r in report["results"].values()), 80)
            json.dumps(report, allow_nan=False)
            replay["trials"].pop()
            with self.assertRaises(ValueError):
                history.summary(replay)
