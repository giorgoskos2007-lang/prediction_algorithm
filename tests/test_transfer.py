from random import Random
import unittest

from the_eye.transfer import Transfer


class TransferTests(unittest.TestCase):
    def test_numeric_example_and_skip(self):
        gate = Transfer()
        self.assertEqual(gate.predict(.25, .75), .25)
        gate.update(1)
        stats = gate.explain()
        self.assertEqual(stats["gain"], .5)
        self.assertEqual(stats["exposure"], .25)
        self.assertEqual(stats["excess"], 0.)
        gate.predict(.25, .75)
        gate.skip()
        self.assertEqual(stats, gate.explain())
        gate.predict(.25, .75)
        gate.update(0)
        self.assertAlmostEqual(gate.explain()["gain"], -.01)

    def test_admit_then_reject_and_recover(self):
        gate = Transfer()
        for _ in range(40):
            gate.predict(.3, .7)
            gate.update(1)
        self.assertAlmostEqual(gate.predict(.3, .7), .5)
        gate.update(0)
        for _ in range(5):
            gate.predict(.3, .7)
            gate.update(0)
        self.assertEqual(gate.predict(.3, .7), .3)
        self.assertEqual(gate.explain()["reason"], "recent loss")
        gate.update(1)
        for _ in range(40):
            gate.predict(.3, .7)
            gate.update(1)
        self.assertGreater(gate.predict(.3, .7), .3)

    def test_unexpected_disagreement(self):
        gate = Transfer()
        for _ in range(40):
            gate.predict(.5, .501)
            gate.update(1)
        self.assertEqual(gate.predict(.5, .9), .5)
        self.assertEqual(gate.explain()["reason"], "unusual disagreement")

    def test_worst_case_budget_both_directions(self):
        for base, alt, outcome in ((.1, .9, 1), (.9, .1, 0), (0., 1., 1), (1., 0., 0)):
            gate = Transfer()
            for _ in range(8):
                gate.predict(base, alt)
                gate.update(outcome)
            p = gate.predict(base, alt)
            self.assertEqual(gate.explain()["reason"], "budget")
            adverse = 1-outcome
            self.assertAlmostEqual((p-adverse)**2 - (base-adverse)**2, gate.BUDGET)
            gate.update(adverse)
            self.assertAlmostEqual(gate.predict(base, alt), base)

    def test_cumulative_budget_under_adversarial_outcomes(self):
        rng = Random(541)
        gate = Transfer()
        excess = 0.
        for _ in range(3000):
            p, q = rng.random(), rng.random()
            issued = gate.predict(p, q)
            self.assertLessEqual(min(p, q), issued)
            self.assertLessEqual(issued, max(p, q))
            y = int(issued < p) if issued != p else int(q > p)
            gate.update(y)
            excess += (issued-y)**2 - (p-y)**2
            self.assertLessEqual(excess, gate.BUDGET + 1e-12)
        self.assertGreater(excess, 0.)

    def test_prediction_protocol(self):
        gate = Transfer()
        with self.assertRaises(ValueError):
            gate.update(0)
        with self.assertRaises(ValueError):
            gate.skip()
        for bad in (True, -.01, 1.01, float("nan"), None):
            with self.assertRaises(ValueError):
                gate.predict(.5, bad)
        gate.predict(.4, .4)
        with self.assertRaises(ValueError):
            gate.predict(.3, .4)
        for bad in (True, 1., -1, 2):
            with self.assertRaises(ValueError):
                gate.update(bad)
        gate.update(1)
        self.assertEqual(gate.explain()["observations"], 1)
