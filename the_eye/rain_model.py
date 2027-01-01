"""Smoothed seasonal transitions for binary daily precipitation."""

from datetime import date
from functools import lru_cache

WINDOW = 45
GLOBAL_STRENGTH = 24
LOCAL_STRENGTH = 20


@lru_cache(maxsize=4096)
def _day(iso):
    d = date.fromisoformat(iso)
    if d.isoformat() != iso:
        raise ValueError("use YYYY-MM-DD dates")
    return d.toordinal(), d.replace(year=2000).toordinal()


def predict(history: list[tuple[str, int]], target: str) -> float:
    """Predict from a contiguous observed prefix ending one or two days earlier."""
    end, season = _day(target)
    if not history:
        return .5
    gap = end - _day(history[-1][0])[0]
    if gap not in (1, 2):
        raise ValueError("last observation must precede the target by one or two days")
    state = history[-1][1]
    first = end - gap - len(history) + 1
    total = matched = wet = local = local_wet = 0
    for i, (iso, event) in enumerate(history):
        when, phase = _day(iso)
        if when != first+i or type(event) is not int or event not in (0, 1):
            raise ValueError("expected consecutive dates and binary labels in time order")
        total += event
        if i >= gap and history[i-gap][1] == state:
            matched += 1
            wet += event
            distance = abs(phase - season)
            if distance <= WINDOW or distance >= 366 - WINDOW:
                local += 1
                local_wet += event

    rate = (total + .5)/(len(history) + 1)
    transition = (wet + GLOBAL_STRENGTH*rate)/(matched + GLOBAL_STRENGTH)
    return (local_wet + LOCAL_STRENGTH*transition)/(local + LOCAL_STRENGTH)
