import json
import math
import unittest

from the_eye import diagnostics as d
from the_eye.training import brier


class DiagnosticTests(unittest.TestCase):
    def test_scores_by_hand(self):
        result = d.score([0.25, 0.5], "01", [0.25, 0.75])
        self.assertEqual(result["brier"], 0.15625)
        self.assertEqual(result["brier"], brier([0.25, 0.5], "01"))
        self.assertAlmostEqual(result["log_loss"], -math.log(0.75 * 0.5) / 2)
        self.assertEqual(result["oracle_mse"], 0.03125)
        self.assertEqual(result["bias"], -0.125)
        self.assertEqual(result["oracle_bias"], -0.125)
        perfect = d.score([0.25], "1", [0.25])
        self.assertEqual(perfect["oracle_mse"], 0)
        self.assertEqual(perfect["bias"], -0.75)
        self.assertEqual(perfect["oracle_bias"], 0)

    def test_log_loss_handles_endpoints_without_changing_brier(self):
        wrong = d.score([1, 0], "01", [0, 1])
        self.assertEqual(wrong["brier"], 1)
        self.assertEqual(wrong["oracle_mse"], 1)
        self.assertAlmostEqual(wrong["log_loss"], -math.log(1e-12))
        right = d.score([0, 1], "01", [0, 1])
        self.assertAlmostEqual(right["log_loss"], 0, places=10)
        self.assertEqual(right["brier"], 0)
        json.dumps([wrong, right], allow_nan=False)

    def test_probability_bins_and_sparse_cutoff(self):
        ps = [i / 10 for i in range(11)] + [math.nextafter(0.1, 0)]
        rows = d.calibration(ps, "01" * 6, ps)
        self.assertEqual([r["lower"] for r in rows], ps[:10])
        self.assertEqual([r["count"] for r in rows], [2] + [1]*8 + [2])
        self.assertEqual(rows[9]["observed"], 0.5)
        self.assertEqual(rows[9]["oracle"], 0.95)
        self.assertTrue(all(r["sparse"] for r in rows))
        row, = d.calibration([0.5]*100, "01"*50, [0.5]*100)
        self.assertFalse(row["sparse"])

    def test_simultaneous_band_and_an_alarm(self):
        # n=400 gives v=100. At 95% simultaneous coverage, each bin
        # gets a 0.005 error budget. The normal-mixture threshold is 200.
        args = ([0.05]*400, "0001"*100, [0.25]*400)
        row, = d.calibration(*args)
        radius = math.sqrt(216 * math.log(200 * math.sqrt(108/8))) / 400
        self.assertAlmostEqual(row["low"], 0.25 - radius)
        self.assertAlmostEqual(row["high"], 0.25 + radius)
        self.assertTrue(row["flagged"])
        stricter, = d.calibration(*args, alpha=0.005)
        self.assertGreater(stricter["high"], row["high"])
        self.assertLess(stricter["low"], row["low"])
        tiny, = d.calibration([0.05], "1", [0.25])
        self.assertEqual((tiny["low"], tiny["high"], tiny["flagged"]), (0, 1, False))

    def test_intervals_do_not_use_the_oracle(self):
        ps = [0.25, 0.75] * 200
        known = d.calibration(ps, "01"*200, ps)
        changed = d.calibration(ps, "01"*200, [0.5]*400)
        for a, b in zip(known, changed, strict=True):
            self.assertNotEqual(a.pop("oracle"), b.pop("oracle"))
            self.assertEqual(a, b)

    def test_paired_seed_summary(self):
        result = d.paired([0.125, -0.125, 0])
        self.assertEqual(result["mean"], 0)
        self.assertEqual(result["count"], 3)
        self.assertAlmostEqual(result["se"], 0.125 / math.sqrt(3))
        self.assertEqual([result[k] for k in ("wins", "losses", "ties")], [1, 1, 1])
        self.assertEqual(d.paired([0.2, 0.2])["se"], 0)

    def test_invalid_inputs(self):
        for f in (d.score, d.calibration):
            for args in (([], "", []), ([0], "01", [1]), ([0], "0", []), ([0], "x", [1])):
                with self.assertRaises(ValueError):
                    f(*args)
            for p in (float("nan"), float("inf"), -0.1, 1.1, None):
                with self.assertRaises(ValueError):
                    f([p], "1", [1])
                with self.assertRaises(ValueError):
                    f([1], "1", [p])
        for alpha in (0, 1, float("nan")):
            with self.assertRaises(ValueError):
                d.calibration([0.5], "0", [0.5], alpha=alpha)
        for diffs in ([], [0.1], [float("inf"), 0.1], [0, float("nan")]):
            with self.assertRaises(ValueError):
                d.paired(diffs)
