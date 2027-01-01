from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from the_eye import external as ext


def fixture():
    first = date(2012, 1, 1)
    first_lines = ",".join(ext.HEADER) + "\nSeattle,2012-01-01,3,0,0,0,rain\n"
    return (first_lines + "".join(
        f"New York,{first + timedelta(days=i)},{val},0,0,0,sun\n"
        for i, val in enumerate(["0.9", "1.0", "1.1"] + ["0"]*1458)
    )).encode()


class ExternalTests(unittest.TestCase):
    def test_isolation_and_threshold(self):
        raw = fixture()
        rows = ext._parse(raw)
        self.assertEqual(len(rows), 1461)
        self.assertEqual(rows[:3], [("2012-01-01", 0), ("2012-01-02", 1), ("2012-01-03", 1)])
        self.assertEqual(rows[59], ("2012-02-29", 0))
        self.assertEqual(rows[-1], ("2015-12-31", 0))
        self.assertEqual(rows, ext._parse(raw.replace(b"3,0,0,0,rain", b"0,0,0,0,sun")))

    def test_invalid_observations(self):
        raw = fixture()
        for value in (b"", b"NaN", b"-9999", b"Inf"):
            with self.assertRaises(ValueError):
                ext._parse(raw.replace(b"0.9", value, 1))
        lines = raw.splitlines()
        for bad in (lines[1:], lines[:-1], lines[:2]+lines[3:], lines[:3]+lines[2:]):
            with self.assertRaises(ValueError):
                ext._parse(b"\n".join(bad))
        with self.assertRaises(ValueError):
            ext._parse(raw.replace(b"Seattle", b"London"))

    def test_reuse_and_integrity(self):
        raw = fixture()
        with TemporaryDirectory() as folder, patch.object(ext, "SHA256", sha256(raw).hexdigest()), \
                patch.object(ext, "urlopen", return_value=BytesIO(raw)) as download, \
                patch("builtins.print"):
            path = Path(folder)/"weather.csv"
            rows = ext.fetch(path)
            self.assertEqual(rows, ext.fetch(path))
            download.assert_called_once_with(ext.URL, timeout=30)
            path.write_bytes(b"edited")
            with self.assertRaises(ValueError):
                ext.fetch(path)
            self.assertEqual(path.read_bytes(), b"edited")

    def test_reject_bad_download(self):
        with TemporaryDirectory() as folder, patch.object(ext, "urlopen", return_value=BytesIO(b"bad")):
            path = Path(folder)/"weather.csv"
            with self.assertRaises(ValueError):
                ext.fetch(path)
            self.assertFalse(path.exists())
