import unittest
from math import pi, sin
from random import Random

from the_eye import challenges as c


class ChallengeTests(unittest.TestCase):
    def test_seed_and_sampling(self):
        self.assertEqual(len(set(c.TASKS)), 5)
        for name in c.TASKS:
            bits, truth = c.simulate(name, 93)
            self.assertEqual(len(bits), 1000)
            self.assertEqual(len(truth), 1000)
            self.assertTrue(all(0 < p < 1 for p in truth))
            self.assertEqual((bits, truth), c.simulate(name, 93))
            self.assertNotEqual(bits, c.simulate(name, 94)[0])
            rng = Random(f"challenges-v1/{name}/93")
            self.assertEqual(bits, [int(rng.random() < p) for p in truth])

    def test_reversal_boundary(self):
        self.assertEqual(c.flip_time([0]*7), 832)
        self.assertEqual(c.flip_time([1]*7), 959)
        self.assertEqual(c.flip_time([1, 0, 1, 0, 0, 0, 0]), 837)
        for seed in range(8):
            bits, truth = c.simulate("late_flip", seed)
            switch = c.flip_time(bits[:7])
            self.assertEqual(c.flip_time(bits), switch)
            self.assertEqual(truth[:7], [.5]*7)
            for t in range(7, 1000):
                repeat = truth[t] if bits[t-1] else 1 - truth[t]
                self.assertAlmostEqual(repeat, .84 if t < switch else .16)

    def test_majority(self):
        bits, truth = c.simulate("majority", 5)
        self.assertEqual(truth[:9], [.5]*9)
        for t in range(9, 1000):
            expected = sorted(bits[t-lag] for lag in (1, 4, 9))[1]
            self.assertEqual(truth[t], .83 if expected else .17)

    def test_sweep_and_controls(self):
        _, truth = c.simulate("sweep", 58)
        self.assertEqual(truth[0], .5)
        self.assertAlmostEqual(truth[600], .5 + .38*sin(2*pi*(600/367 + 1.5)))
        self.assertEqual(truth, c.simulate("sweep", 59)[1])
        for name, p in (("near_fair", .48), ("infrequent", .06)):
            self.assertEqual(c.simulate(name, 59)[1], [p]*1000)

    def test_invalid_inputs(self):
        for seed in (True, 1.5, -1):
            with self.assertRaises(ValueError):
                c.simulate("sweep", seed)
        with self.assertRaises(ValueError):
            c.simulate("other", 0)
        for bits in ([0]*6, [2]*7, [None]*7):
            with self.assertRaises(ValueError):
                c.flip_time(bits)
