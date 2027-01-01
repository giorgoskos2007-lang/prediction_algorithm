import math
import random
import unittest

from the_eye.selector import BOUND, PRIOR, Selector


class SelectorTests(unittest.TestCase):
    def test_hand_calculation(self):
        model = Selector()
        ps = dict(base=0, challenger=1, cycle=1, transfer=1)
        e = math.exp(-2)
        expected = .5 + math.log((.7*e + .3)/(.7 + .3*e))/4
        self.assertAlmostEqual(model.predict(ps), expected)
        self.assertAlmostEqual(model.explain()["weights"]["base"], 1 - expected)
        model.update(1)
        # Both tracks start with the same prior, only a quarter redistributes.
        expected = .995 * (.7*e / (.7*e+.3)) + .005 * .7
        self.assertAlmostEqual(model.explain()["posterior"]["base"], expected)

    def test_validation_and_ownership(self):
        model = Selector()
        with self.assertRaises(ValueError):
            model.update(1)
        for ps in ({}, dict(PRIOR, extra=0), dict(PRIOR, cycle=True),
                   dict(PRIOR, base=-.1), dict(PRIOR, transfer=float("nan"))):
            with self.assertRaises(ValueError):
                model.predict(ps)
        ps = PRIOR.copy()
        p = model.predict(ps)
        ps.clear()
        model.explain()["posterior"].clear()
        with self.assertRaises(ValueError):
            model.predict(PRIOR)
        for bad in (None, True, 2, 1.):
            with self.assertRaises(ValueError):
                model.update(bad)
        self.assertEqual(model.explain()["probability"], p)
        model.update(0)
        self.assertEqual(model.explain()["observations"], 1)

    def test_convexity_and_cumulative_bound_every_prefix(self):
        model = Selector()
        rng = random.Random(971)
        excess = 0.
        for t in range(2000):
            ps = {k: rng.random() for k in PRIOR} if t % 3 else dict.fromkeys(PRIOR, .3)
            p = model.predict(ps)
            weights = model.explain()["weights"]
            self.assertAlmostEqual(sum(weights.values()), 1)
            self.assertTrue(all(v >= 0 for v in weights.values()))
            self.assertAlmostEqual(sum(ps[k]*w for k, w in weights.items()), p)
            y = int(p < ps["base"]) if t < 1000 else rng.randrange(2)
            excess += (p-y)**2 - (ps["base"]-y)**2
            self.assertLessEqual(excess, BOUND + 1e-10)
            model.update(y)

    def test_switch_after_long_run(self):
        model = Selector()
        ps = dict(base=0, challenger=1, cycle=.5, transfer=.5)
        for _ in range(2000):
            model.predict(ps)
            model.update(0)
        self.assertLess(model.predict(ps), .01)
        model.update(1)
        for _ in range(60):
            model.predict(ps)
            model.update(1)
        self.assertGreater(model.predict(ps), .95)
