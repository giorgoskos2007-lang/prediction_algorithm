from datetime import date, timedelta
from unittest import TestCase
from unittest.mock import patch

from the_eye import (admission, arena, confirmation, expedition, expedition_report,
                     library, weather_exam, weather_report)


class ConfirmationTests(TestCase):
    def test_strict_admission(self):
        choice = ["if", 3, 5, 6]
        audit = dict(selected=choice, trials=[dict(spec=["rate"],validation=.3),
                     dict(spec=["lag", 1],validation=.21), dict(spec=choice,validation=.20)])
        self.assertFalse(admission.admit(audit))
        audit["trials"][-1]["validation"] = .19
        self.assertTrue(admission.admit(audit))
        audit["selected"] = ["lag", 1]
        self.assertFalse(admission.admit(audit))

    def test_compare_to_full_arena(self):
        practice = []
        snapshot = dict(practice=practice, bank=library.build({}))
        row = expedition.trial(("interaction", 64, snapshot))
        expedition_report.verify(row, "interaction", 64)
        candidate = confirmation.trial(("interaction", 64, practice))
        for key in ("combined", "with_formula"):
            self.assertEqual(candidate["forecasts"][key], row["forecasts"][key])
        expected = "with_formula" if candidate["accepted"] else "combined"
        self.assertEqual(candidate["forecasts"]["gated"], row["forecasts"][expected])
        row["forecasts"]["portfolio"][0] = -.01
        with self.assertRaises(ValueError):
            expedition_report.verify(row, "interaction", 64)

    def test_history_cutoff(self):
        first = date(2012,1,1)
        days = [((first+timedelta(days=i)).isoformat(), int(i%7 < 2)) for i in range(1461)]
        def prior(bits, **snapshot):
            return dict(forecasts={"prior":[.5]*200})
        with patch.object(arena, "evaluate", prior):
            a = weather_exam.replay(days, {})
            changed = days[:913]+[(d,1-y) for d,y in days[913:]]
            b = weather_exam.replay(changed, {})
        for key in a[0]["forecasts"]:
            count = 54 if key.endswith("_delayed") else 53
            self.assertEqual(a[0]["forecasts"][key][:count], b[0]["forecasts"][key][:count])
        report = weather_exam.summarize(a)
        self.assertEqual(report["count"], 600)
        self.assertEqual(report["methods"]["prior"]["brier"], .25)
        self.assertEqual(report["methods"]["prior"]["calibration"][0]["count"], 600)

    def test_resampling(self):
        self.assertEqual(weather_report.interval([.125]*60), (.125,.125))
        with self.assertRaises(ValueError):
            weather_report.interval([.5]*31)
