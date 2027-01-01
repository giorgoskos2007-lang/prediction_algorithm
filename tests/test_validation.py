import unittest

from the_eye import confirmation, research, validation, validation_report


class ValidationTests(unittest.TestCase):
    def test_strict_window(self):
        for size in (799, 801):
            with self.assertRaises(ValueError):
                validation.screen([0]*size)
        bits, _ = research.simulate("gaps", 74)
        _, audit = validation.screen(bits[:800])
        self.assertEqual(audit["search"]["size"], sum(y is not None for y in bits[:600]))
        self.assertEqual(audit["validation"]["count"], sum(y is not None for y in bits[600:800]))

    def test_comparator_and_fallback(self):
        rows = []
        for seed in (84, 85):
            job = ("rare", seed, [])
            row = validation.trial(job)
            self.assertEqual(row["forecasts"]["combined"], confirmation.trial(job)["forecasts"]["combined"])
            self.assertFalse(row["accepted"])
            rows.append(row)
        summary = validation_report.summarize(rows)
        self.assertEqual(summary["gain"]["ties"], 2)
        self.assertEqual(validation_report.aggregate([summary])["gain"], 0)

    def test_no_seed_reuse(self):
        self.assertTrue(set(confirmation.SEEDS).isdisjoint(validation.SEEDS))
