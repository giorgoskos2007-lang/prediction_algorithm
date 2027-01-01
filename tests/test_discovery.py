import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from the_eye import discovery, history, training


class SearchTests(unittest.TestCase):
    def test_exact_tails(self):
        for i, p in enumerate([2/16, 10/16, 1, 10/16, 2/16]):
            self.assertEqual(discovery.fair_tail(i, 4), p)
        self.assertEqual(discovery.fair_tail(2, 5), 1)

    def test_changing_future_bits(self):
        bits = discovery.simulate("xor", 100, 103)
        decision = discovery.propose(bits[:80], 60)
        ref = discovery.score(bits, decision)
        for i in range(80, 100):
            changed = bits[:i] + bits[i:].translate(str.maketrans("01", "10"))
            other = discovery.score(changed, decision)
            self.assertEqual(ref["forecasts"][:i-79], other["forecasts"][:i-79])
        self.assertEqual(len(decision["candidates"]), 36)

    def test_search_and_replay(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "db"
            run = history.discover(path, training.Plan(1000, 3, 100))
            data = history.load(path, history.replay(path, run))
            stats = history.summary(data)["results"]
            for name, rule in (("delay", "7"), ("xor", "1^2"), ("repeat", "1")):
                self.assertEqual(stats[name]["confirmations"], {rule: 3})
            self.assertEqual(data["parent"], run)
            self.assertEqual(len(data["trials"]), 18)
