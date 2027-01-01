"""Read a pinned NOAA-derived Seattle daily precipitation extract."""
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import StringIO
from pathlib import Path
import sys
from urllib.request import urlopen

VERSION = "a735a05fc80c88d30a3deed8496cd4e18025103c"
URL = f"https://raw.githubusercontent.com/vega/vega-datasets/{VERSION}/data/seattle-weather.csv"
SHA256 = "0845078a290b48e3149ab8639966824110a251db4e06fc144c06ebb534af23be"
HEADER = ["date", "precipitation", "temp_max", "temp_min", "wind", "weather"]


def _parse(raw: bytes) -> list[tuple[str, int]]:
    rows = csv.reader(StringIO(raw.decode("utf-8")), strict=True)
    if next(rows, []) != HEADER:
        raise ValueError("unexpected Seattle weather columns")
    expected = date(2012, 1, 1)
    results = []
    for row in rows:
        if len(row) != len(HEADER) or row[0] != expected.isoformat():
            raise ValueError(f"expected a complete row for {expected}")
        try:
            mm = Decimal(row[1])
        except InvalidOperation as exc:
            raise ValueError(f"invalid precipitation on {expected}") from exc
        if not mm.is_finite() or mm < 0:
            raise ValueError(f"invalid precipitation on {expected}")
        results.append((row[0], int(mm >= 1)))
        expected += timedelta(days=1)
    if expected != date(2016, 1, 1):
        raise ValueError("expected exactly 2012 through 2015")
    return results


def _verify(raw):
    if sha256(raw).hexdigest() != SHA256:
        raise ValueError("Seattle file differs from the pinned snapshot")
    return _parse(raw)


def load(path) -> list[tuple[str, int]]:
    return _verify(Path(path).read_bytes())


def fetch(path):
    """Reuse a verified copy on repeat imports. Refuse to overwrite any file."""
    path = Path(path)
    if path.exists():
        return load(path)
    with urlopen(URL, timeout=30) as response:
        raw = response.read(48220)
    rows = _verify(raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    print("Retrieved", URL, datetime.now(timezone.utc).isoformat(), SHA256)
    return rows


if __name__ == "__main__":
    print(len(fetch(sys.argv[1])), "daily observations")
