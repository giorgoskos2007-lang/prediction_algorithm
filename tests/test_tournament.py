from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from the_eye import adaptation, followup, patterns, research, rounds, tournament


class TournamentTests(unittest.TestCase):
    def test_lag_discovery(self):
        self.assertEqual(len(set(patterns.MASKS)), 120)
        self.assertTrue(all(x.bit_count() == 3 for x in patterns.MASKS))
        choice, scores, _ = patterns.select([0]*800, [.5]*200)
        self.assertEqual(choice[0], 0)
        self.assertAlmostEqual(scores["0"], (1/592)**2)
        self.assertEqual(scores["base"], .25)
        winner, _, _ = patterns.select([0]*800, [0.]*200)
        self.assertIsNone(winner)
        with self.assertRaises(ValueError):
            patterns.select([0]*801, [.4]*200)

    def test_checkpoint_integrity(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"entry.trial"
            rounds.save(path, {"a": 5})
            self.assertEqual(rounds.load(path), {"a": 5})
            path.write_bytes(path.read_bytes()[:-1]+b"0")
            with self.assertRaises(ValueError):
                rounds.load(path)
            with self.assertRaises(ValueError):
                rounds.run(Path(folder), 1)
            with self.assertRaises(ValueError):
                rounds.run(Path(folder), 0)

    def test_future_and_reproduction(self):
        bits, _ = research.simulate("gaps", 73)
        bank = [next(research.practice())]
        original = list(tournament.stream(bits, bank))
        t = original[30][0]
        changed = bits[:t]+[None if y is None else 1-y for y in bits[t:]]
        self.assertEqual(original[:31], list(tournament.stream(changed, bank))[:31])
        prior = list(adaptation.forecast(bits, [followup.CHOICE], bank))
        for index, row, *_ in original:
            earlier = prior[index-800][1]
            self.assertEqual(row["base"], earlier["base"])
            self.assertEqual(row["transfer"], earlier["transfer"])
            self.assertEqual(row["challenger"], earlier[followup.KEY])

    def test_fixed_trial(self):
        job = ("late_flip", 55, [])
        row = rounds.trial(job)
        self.assertEqual(row, rounds.trial(job))
        self.assertEqual(row["indices"], list(range(800, 1000)))
        self.assertEqual(row["forecasts"]["selective"], row["forecasts"]["base"])
        self.assertEqual(len(row["audit"]["validation"]), 121)

    def test_scoring_audit(self):
        from the_eye import round_report
        row = rounds.trial(("interaction", 42, []))
        round_report.check(row, "interaction", 42)
        row["scores"]["pattern"]["brier"] += .001
        with self.assertRaises(ValueError):
            round_report.check(row, "interaction", 42)
