import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from the_eye import aggregate, history, stress, training


class AggregateTests(unittest.TestCase):
    def test_symmetric_and_unanimous(self):
        experts = {k: [0.25, 0.75] for k in stress.MODELS}
        for p, expected in zip(aggregate.combine(experts, "rate", "01"), [0.25, 0.75]):
            self.assertAlmostEqual(p, expected)
        opposing = {k: [float(i % 2)] for i, k in enumerate(stress.MODELS)}
        opposing["rate"] = [0.5]
        opposing["fair"] = [0.5]
        self.assertAlmostEqual(aggregate.combine(opposing, "rate", "0")[0], 0.5)

    def test_extreme_loss_recovery(self):
        experts = {k: [float(i % 2)] * 3000 for i, k in enumerate(stress.MODELS)}
        p = aggregate.combine(experts, "rate", "0"*1000+"1"*2000)
        self.assertAlmostEqual(p[999], 0)
        self.assertAlmostEqual(p[-1], 1)
        self.assertLessEqual(training.brier(p, "0"*1000+"1"*2000)*3000, 1001.25)

    def test_every_prefix(self):
        bits = stress.simulate("xor", 100, 103)
        ref = aggregate.evaluate(bits)
        for i in range(80, 100):
            changed = bits[:i] + bits[i:].translate(str.maketrans("01", "10"))
            other = aggregate.evaluate(changed)
            self.assertEqual(ref["forecasts"][:i-79], other["forecasts"][:i-79])
            aggregate.verify(other)

    def test_reversal_and_replay(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "db"
            run = history.run_stress(path, training.Plan(5000, 3, 100), ["reversal"],
                                     protected=True)
            data = history.load(path, history.replay(path, run))
            stats = history.summary(data)["results"]["reversal"]
            self.assertGreater(stats["guarded"], 0.4)
            self.assertLess(stats["brier"], 0.2)
            data["trials"][0]["scores"]["two"] = 0
            with self.assertRaises(ValueError):
                history.summary(data)
