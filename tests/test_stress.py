import unittest

from the_eye import stress, training


class StressTests(unittest.TestCase):
    def test_first_two_updates_by_hand(self):
        tables = dict(rate=0.25, one={"1": 0.75}, two={"01": 0.8})
        p = stress.streams("0110", 2, tables)
        self.assertEqual(p["two"], [0.8, 0.5])
        self.assertEqual(p["recent"], [0.5, 0.75])
        experts = [0.25, 0.5, 0.75, 0.8, 0.5, 0.25]
        self.assertAlmostEqual(p["blend"][0], sum(experts)/6)
        weights = [0.995*x/sum(experts)+0.005/6 for x in experts]
        after = [0.25, 0.5, 0.75, 0.5, 0.75, 0.25]
        self.assertAlmostEqual(p["blend"][1], sum(w*x for w, x in zip(weights, after)))

    def test_decay_and_extremes(self):
        p = stress.streams("0100", 2, dict(rate=0, one={}, two={}))
        self.assertAlmostEqual(p["recent"][1], 1.47/1.97)
        for bits in ("0"*100, "1"*100, "0"*60+"1"*40):
            trial = stress.evaluate(bits)
            self.assertTrue(all(0 <= score <= 1 for score in trial["scores"].values()))
        self.assertEqual(stress.evaluate("0"*100)["selected"], "rate")

    def test_every_cutoff(self):
        bits = stress.simulate("xor", 105, 100)
        t = stress.evaluate(bits)
        predictions = stress.streams(bits, 63, t["tables"])
        for i in range(63, 105):
            changed = bits[:i] + bits[i:].translate(str.maketrans("01", "10"))
            other = stress.evaluate(changed)
            self.assertEqual(t["tables"], other["tables"])
            p = stress.streams(changed, 63, other["tables"])
            for name in stress.MODELS:
                self.assertEqual(predictions[name][:i-62], p[name][:i-62])
            if i >= 84:
                for key in ("selected", "validation", "threshold", "raw", "static"):
                    self.assertEqual(t[key], other[key])
                self.assertEqual(t["forecasts"][:i-83], other["forecasts"][:i-83])

    def test_scenarios(self):
        trials = stress.experiment(training.Plan(5000, 5, 100))
        stats = {s: stress.summarize([t for t in trials if t["scenario"] == s])
                 for s in stress.SCENARIOS}
        for s in ("repeat", "xor", "switch"):
            self.assertGreater(stats[s]["gain"], 0.05)
        self.assertEqual(stats["xor"]["winners"]["two"], 5)
        self.assertLess(stats["switch"]["brier"], stats["switch"]["static"])
        self.assertLess(stats["reversal"]["models"]["blend"], 0.2)
        for s in ("biased", "noise"):
            self.assertAlmostEqual(stats[s]["gain"], 0, delta=0.002)
        self.assertAlmostEqual(stats["biased"]["baseline"], 0.1971, delta=0.01)
        self.assertEqual(stats["biased"]["count"], 5000)

    def test_corruption_and_invalid_inputs(self):
        with self.assertRaises(ValueError):
            stress.simulate("unknown", 100, 1)
        with self.assertRaises(ValueError):
            stress.evaluate("?" * 105)
        t = stress.evaluate("01"*50)
        t["scores"]["rate"] += 0.001
        with self.assertRaises(ValueError):
            stress.summarize([t, t])


class StressHistoryTests(unittest.TestCase):
    def test_exact_replay_and_original_protocol(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from the_eye import history
        with TemporaryDirectory() as folder:
            path = Path(folder) / "db"
            plan = training.Plan(500, 3, 100)
            old = history.run(path, plan)
            batch = history.run_stress(path, plan, ["switch", "xor"])
            original = history.load(path, batch)
            self.assertEqual(list(history.summary(original)["results"]), ["switch", "xor"])
            for index in (old, batch):
                result = history.load(path, history.replay(path, index))
                self.assertEqual(result["parent"], index)
                self.assertEqual(result["trials"], history.load(path, index)["trials"])
            with self.assertRaises(ValueError):
                history.run_stress(path, plan, ["xor"], batch)
            with self.assertRaises(ValueError):
                history.run_stress(path, plan, ["xor", "xor"])
            self.assertEqual(len(history.list_runs(path)), 4)
