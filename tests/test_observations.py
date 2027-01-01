from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from the_eye import observations as obs


def fixture():
    first = date(2012, 1, 1)
    return (",".join(obs.HEADER) + "\n" + "".join(
        f"{first + timedelta(days=i)},{val},0,0,0,sun\n"
        for i, val in enumerate(["0.9", "1.0", "1.1"] + ["0"]*1458)
    )).encode()


class ObservationTests(unittest.TestCase):
    def test_import_and_cache(self):
        raw = fixture()
        with TemporaryDirectory() as folder, patch.object(obs, "SHA256", sha256(raw).hexdigest()), \
                patch.object(obs, "urlopen", return_value=BytesIO(raw)) as download, \
                patch("builtins.print"):
            path = Path(folder)/"data.csv"
            rows = obs.fetch(path)
            self.assertEqual(rows[:3], [("2012-01-01", 0), ("2012-01-02", 1), ("2012-01-03", 1)])
            self.assertEqual(rows[59], ("2012-02-29", 0))
            self.assertEqual(rows[-1], ("2015-12-31", 0))
            self.assertEqual(rows, obs.fetch(path))
            download.assert_called_once_with(obs.URL, timeout=30)
            path.write_bytes(b"edited")
            with self.assertRaises(ValueError):
                obs.fetch(path)
            self.assertEqual(path.read_bytes(), b"edited")

    def test_errors(self):
        raw = fixture()
        for value in (b"", b"NaN", b"-9999", b"Inf"):
            with self.assertRaises(ValueError):
                obs._parse(raw.replace(b"0.9", value, 1))
        lines = raw.splitlines()
        for bad in (lines[1:], lines[:-1], lines[:2]+lines[3:], lines[:2]+lines[1:]):
            with self.assertRaises(ValueError):
                obs._parse(b"\n".join(bad))

    def test_corrupt_response_is_not_saved(self):
        with TemporaryDirectory() as folder, patch.object(obs, "urlopen", return_value=BytesIO(b"bad")):
            path = Path(folder)/"weather.csv"
            with self.assertRaises(ValueError):
                obs.fetch(path)
            self.assertFalse(path.exists())
