"""Normalize statistical periods to ISO dates."""

from __future__ import annotations

import calendar
import re
from datetime import date


def period_bounds(period: str, frequency: str | None = None) -> tuple[date, date, str]:
    text = period.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T.*", text):
        day = date.fromisoformat(text[:10])
        return day, day, "H"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        day = date.fromisoformat(text)
        return day, day, "D"
    if re.fullmatch(r"\d{4}-\d{2}", text) or re.fullmatch(r"\d{4}M\d{2}", text):
        year, month = _year_month(text)
        last = calendar.monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last), "M"
    quarter = re.fullmatch(r"(\d{4})-?Q([1-4])", text) or re.fullmatch(r"(\d{4})K([1-4])", text)
    if quarter:
        year = int(quarter.group(1))
        q = int(quarter.group(2))
        start_month = (q - 1) * 3 + 1
        end_month = start_month + 2
        last = calendar.monthrange(year, end_month)[1]
        return date(year, start_month, 1), date(year, end_month, last), "Q"
    semester = re.fullmatch(r"(\d{4})-?S([1-2])", text)
    if semester:
        year = int(semester.group(1))
        if semester.group(2) == "1":
            return date(year, 1, 1), date(year, 6, 30), "S"
        return date(year, 7, 1), date(year, 12, 31), "S"
    if re.fullmatch(r"\d{4}", text):
        year = int(text)
        freq = frequency or "A"
        return date(year, 1, 1), date(year, 12, 31), freq
    raise ValueError(f"Unsupported period: {period}")


def _year_month(text: str) -> tuple[int, int]:
    if "M" in text:
        year, month = text.split("M")
        return int(year), int(month)
    year, month = text.split("-")
    return int(year), int(month)
