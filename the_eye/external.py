"""Verify the two-city NOAA extract and return only New York event labels."""

import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys
from urllib.request import urlopen

VERSION = "a735a05fc80c88d30a3deed8496cd4e18025103c"
URL = f"https://raw.githubusercontent.com/vega/vega-datasets/{VERSION}/data/weather.csv"
SHA256 = "27219f1ca8dbd94c9b6f4b9f4f52ab2f1eb33dfdcf719cd9fc6481ed50b74549"
SIZE = 121417
HEADER = ["location", "date", "precipitation", "temp_max", "temp_min", "wind", "weather"]


def _parse(raw: bytes) -> list[tuple[str, int]]:
    rows = csv.reader(StringIO(raw.decode("utf-8")), strict=True)
    if next(rows, []) != HEADER:
        raise ValueError("unexpected two-city weather columns")
    expected = date(2012, 1, 1)
    results = []
    for row in rows:
        if len(row) != len(HEADER) or row[0] not in ("Seattle", "New York"):
            raise ValueError("malformed weather row or unknown location")
        if row[0] != "New York":
            continue
        if row[1] != expected.isoformat():
            raise ValueError(f"expected a New York observation on {expected}")
        try:
            mm = Decimal(row[2])
        except InvalidOperation as exc:
            raise ValueError(f"missing or invalid precipitation on {expected}") from exc
        if not mm.is_finite() or mm < 0:
            raise ValueError(f"invalid precipitation on {expected}")
        results.append((row[1], int(mm >= 1)))
        expected += timedelta(days=1)
    if expected != date(2016, 1, 1):
        raise ValueError("expected exactly 2012 through 2015 for New York")
    return results


def _verify(raw: bytes) -> list[tuple[str, int]]:
    if sha256(raw).hexdigest() != SHA256:
        raise ValueError("two-city weather file differs from pinned snapshot")
    return _parse(raw)


def load(path) -> list[tuple[str, int]]:
    return _verify(Path(path).read_bytes())


def fetch(path) -> list[tuple[str, int]]:
    """Reuse verified local data or download once without replacing files."""
    path = Path(path)
    if path.exists():
        return load(path)
    with urlopen(URL, timeout=30) as response:
        raw = response.read(SIZE + 1)
    rows = _verify(raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    print("Retrieved", URL, datetime.now(timezone.utc).isoformat(), SHA256)
    return rows


if __name__ == "__main__":
    print(len(fetch(sys.argv[1])), "New York daily observations")
