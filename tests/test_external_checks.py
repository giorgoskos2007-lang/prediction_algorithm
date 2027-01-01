from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from the_eye import (city_replay, generalization, ledger, research, validation,
                     weather_exam)


class ExternalChecks(unittest.TestCase):
    def test_equivalent_to_frozen_method(self):
        for name in ("interaction","noise"):
            bits, _ = research.simulate(name, 67)
            result = generalization.evaluate(bits, [])
            previous = validation.trial((name, 67, []))
            self.assertEqual(result["forecasts"], previous["forecasts"])
            self.assertEqual(result["search"], previous["search"])
            self.assertEqual(result["validation"], previous["validation"])

    def test_tripwire_for_invalid_history(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(ValueError):
                city_replay.evaluate([("2012-01-01",0)]*1400, "test", root)
            self.assertFalse(list(root.iterdir()))

    def test_city_cutoffs_and_restart(self):
        first = date(2004,1,1)
        data = [((first+timedelta(days=i)).isoformat(), int(i%4 == 1)) for i in range(1400)]
        with TemporaryDirectory() as d:
            root = Path(d)
            result = city_replay.evaluate(data, "test", root)
            for lag in (1, 2):
                with ledger.Ledger(root/f"test-{lag}.sqlite3", mode="replay") as book:
                    as_of = data[801][0]+"T00:00:00Z"
                    stats = book.summary(as_of=as_of)
                    self.assertEqual(stats["pending"], lag)
                    self.assertEqual(stats["count"], 2-lag)
                    records = book.records(as_of=as_of)
                    self.assertEqual(records[0]["benchmark"],
                                     weather_exam.month_rate(data[:801-lag],data[800][0]))
                    self.assertIsNone(records[1]["outcome"])
                    self.assertEqual(book.summary()["count"],600)
            self.assertEqual(result["report"]["events"], 150)
            with self.assertRaises(FileExistsError):
                city_replay.evaluate(data, "test", root)
