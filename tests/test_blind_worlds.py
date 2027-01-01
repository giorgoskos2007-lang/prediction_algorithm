from math import tanh
from random import Random
import unittest

from the_eye import blind_worlds as w


class BlindWorldTests(unittest.TestCase):
    def test_exact_conditional_replay(self):
        for name in w.TASKS:
            with self.subTest(name=name):
                bits, truth = w.simulate(name, 37)
                self.assertEqual(len(bits), 1000)
                self.assertEqual(len(truth), 1000)
                self.assertTrue(all(0 < p < 1 for p in truth))
                self.assertEqual((bits, truth), w.simulate(name, 37))
                params = w.parameters(name, 37)
                self.assertNotEqual(params, w.parameters(name, 38))
                rng = Random(f"{w.VERSION}/{name}/37/innovations")
                for t, p in enumerate(truth):
                    self.assertEqual(p, w._probability(name, params, bits[:t]))
                    self.assertEqual(bits[t], int(rng.random() < p))

    def test_logic(self):
        args = dict(lags=[1, 2, 3, 4], invert=0, error=.1)
        self.assertEqual(w._probability("even_split", args, [1]*3), .5)
        self.assertEqual(w._probability("even_split", args, [1, 1, 0, 0]), .9)
        self.assertEqual(w._probability("even_split", args, [1, 1, 1, 0]), .1)
        vote = dict(lags=[1, 2, 3, 4, 5], flips=[1, 1, 0, 0, 0], error=.2)
        self.assertEqual(w._probability("signed_vote", vote, [1, 0, 0, 0, 0]), .8)
        self.assertEqual(w._probability("signed_vote", vote, [0, 0, 0, 0, 1]), .2)

    def test_other_laws(self):
        self.assertEqual(w._probability("random_rate", dict(rate=.6), [1]), .6)
        self.assertEqual(w._probability("phase_table", dict(table=[.1,.2]), [0]*5), .2)
        drift = dict(center=4, width=2, direction=-1, height=.3)
        self.assertEqual(w._probability("smooth_step", drift, [1]*4), .5)
        self.assertAlmostEqual(w._probability("smooth_step", drift, [1]*6), .5-.3*tanh(1))
        args = dict(window=3, strength=.5)
        self.assertAlmostEqual(w._probability("balance", args, [0,1,1,0]), .5-.42*tanh(.5))

    def test_invalid(self):
        for name, seed in [("bad", 1), ("balance", True), ("balance", -1)]:
            with self.assertRaises(ValueError):
                w.simulate(name, seed)
