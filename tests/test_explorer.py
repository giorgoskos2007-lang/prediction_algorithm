import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from the_eye import explorer as e


class ExplorerTests(unittest.TestCase):
    def test_paired_score_and_bins(self):
        rows = [dict(outcomes="1", oracle=[.8], forecasts={"portfolio": [p]},
                     scores={"combined": {"brier": .25}, "portfolio": {"brier": (1-p)**2}})
                for p in (1, 0)]
        result = e.summary(rows, .05)["methods"]["portfolio"]
        self.assertEqual(result["mean"], -.25)
        self.assertEqual(result["se"], .5)
        self.assertEqual((result["wins"], result["losses"]), (1, 1))
        self.assertEqual([b["count"] for b in result["bins"]], [1, 1])

    def test_safe_embedding(self):
        attack = "</script><script>alert('unsafe')</script>"
        page = e.render([attack])
        self.assertNotIn(attack, page)
        payload = page.split('id="data">')[1].split('</script>')[0]
        self.assertEqual(json.loads(payload), [attack])
        self.assertNotIn("innerHTML", page)

    def test_missing_and_damaged_trials(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            plan = dict(tasks=["noise"], seeds=[2, 3])
            e.rounds.save(folder/"plan.record", plan)
            with patch.object(e.expedition, "plan", return_value=plan):
                with self.assertRaises(FileNotFoundError):
                    e.collect(folder)
                (folder/"noise-2.trial").write_bytes(b"bad\n{}")
                with self.assertRaises(ValueError):
                    e.collect(folder)
