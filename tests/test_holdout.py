from random import Random
import unittest

from the_eye import holdout as h


class HoldoutTests(unittest.TestCase):
    def test_draws(self):
        self.assertEqual(len(set(h.TASKS)), 4)
        for task in h.TASKS:
            bits, truth = h.simulate(task, 7)
            self.assertEqual(len(bits), 1000)
            self.assertEqual(len(truth), 1000)
            rng = Random(f"holdout-v1/{task}/7")
            self.assertEqual(bits, [int(rng.random() < p) for p in truth])
            self.assertTrue(all(0 < p < 1 for p in truth))
            self.assertEqual((bits, truth), h.simulate(task, 7))
            self.assertNotEqual(bits, h.simulate(task, 8)[0])

    def test_run_lengths(self):
        bits, truth = h.simulate("renewal", 2)
        self.assertEqual(truth[0], .5)
        for t in range(1, len(bits)):
            tail = bits[:t]
            n = 1
            while n < t and tail[-1-n] == tail[-1]:
                n += 1
            repeat = truth[t] if tail[-1] else 1-truth[t]
            self.assertAlmostEqual(repeat, .95 if n < 3 else .68 if n < 6 else .09)

    def test_feedback(self):
        bits, truth = h.simulate("feedback", 3)
        self.assertEqual(truth[0], .5)
        self.assertAlmostEqual(truth[1], .58 if bits[0] else .42)
        for t in (2, 20, 999):
            centered = sum(.16 * (bits[t-i-1]-.5) * .8**i for i in range(t))
            self.assertAlmostEqual(truth[t], .5 + centered)

    def test_gated_lag_and_rare_clusters(self):
        bits, truth = h.simulate("remote_gate", 6)
        self.assertEqual(truth[:23], [.5]*23)
        for t in range(23, 1000):
            flip = bits[t-3] and bits[t-12]
            self.assertEqual(truth[t] > .5, bits[t-23] != flip)
        bits, truth = h.simulate("rare_burst", 4)
        last = -10
        for t in range(1000):
            expected = .008 if t % 381 < 127 else .035 if t % 381 < 254 else .012
            self.assertAlmostEqual(truth[t], expected + .18*(t-last <= 4))
            if bits[t]:
                last = t

    def test_bad_arguments(self):
        for args in [("unknown", 1), ("feedback", -1), ("feedback", True)]:
            with self.assertRaises(ValueError):
                h.simulate(*args)
