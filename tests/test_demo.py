import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from demo import build
from the_eye import history, training


class OfflineDemoTests(unittest.TestCase):
    def setUp(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "db"
            run = history.run_exam(path, training.Plan(100, 2, 101), ["seasonal", "noise"])
            self.record = history.load(path, run)

    def test_self_contained_first_seed_and_full_results(self):
        page = build.build(self.record)
        self.assertNotIn("%%", page)
        self.assertNotIn("<script src=", page)
        self.assertNotIn("<link ", page)
        data = build.payload(self.record)
        self.assertEqual(set(data["replay"]), {"seasonal", "noise"})
        for trial in self.record["trials"]:
            name = trial["scenario"]
            if trial["seed"] == 101:
                self.assertEqual(data["replay"][name]["bits"], trial["observations"])
            self.assertEqual(data["results"][name]["count"], 40)

    def test_rejects_mismatched_engine(self):
        self.record["protocol"]["profile"]["engine"] = "different"
        with self.assertRaises(ValueError):
            build.build(self.record)

    def test_rejects_changed_stream(self):
        trial = self.record["trials"][0]
        bits = trial["observations"]
        trial["observations"] = str(1 - int(bits[0])) + bits[1:]
        with self.assertRaises(ValueError):
            build.build(self.record)
