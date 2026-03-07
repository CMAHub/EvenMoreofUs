from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List


def weekly_range(start_date: date, end_date: date) -> List[date]:
    cursor = start_date
    while cursor.weekday() != 0:
        cursor -= timedelta(days=1)
    weeks = []
    while cursor <= end_date:
        weeks.append(cursor)
        cursor += timedelta(days=7)
    return weeks


def month_range(start: str, end: str) -> List[str]:
    sy, sm = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    y, m = sy, sm
    out = []
    while (y < ey) or (y == ey and m <= em):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            y += 1
            m = 1
    return out


def is_holiday_week(week_start: date, holiday_ranges: List[Dict[str, str]]) -> bool:
    week_end = week_start + timedelta(days=6)
    for hr in holiday_ranges:
        hs = date.fromisoformat(hr["start"])
        he = date.fromisoformat(hr["end"])
        if hs <= week_end and he >= week_start:
            return True
    return False


def _end_of_month(year: int, month: int) -> date:
    if month == 12:
        return date(year, 12, 31)
    return date(year, month + 1, 1) - timedelta(days=1)


def month_contains_holiday_days(month: str, holiday_ranges: List[Dict[str, str]]) -> int:
    year, mon = map(int, month.split("-"))
    start = date(year, mon, 1)
    end = _end_of_month(year, mon)
    total = 0
    for hr in holiday_ranges:
        hs = date.fromisoformat(hr["start"])
        he = date.fromisoformat(hr["end"])
        overlap_start = max(start, hs)
        overlap_end = min(end, he)
        if overlap_start <= overlap_end:
            total += (overlap_end - overlap_start).days + 1
    return total
