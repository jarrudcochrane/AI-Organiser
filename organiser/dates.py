"""Deterministic date handling.

The AI is told today's date, but we never trust it with date maths. Anything it
returns is re-validated here, and the offline extractor uses these same rules.

Conventions (documented because "Friday" is genuinely ambiguous):
  * "Friday" / "by Friday"   -> the next Friday strictly after the note date
  * "next Friday"            -> the Friday of the following calendar week
  * "next week"              -> the Monday of the following calendar week
  * "end of week" / "EOW"    -> this week's Friday (next week's if the note is written on a weekend)
  * "today" / "EOD"          -> the note date
"""
from __future__ import annotations

import calendar
import re
from datetime import date, timedelta

WEEKDAYS = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}
MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
MONTHS.update({name.lower(): i for i, name in enumerate(calendar.month_abbr) if name})

_MONTH_RE = "|".join(sorted(MONTHS, key=len, reverse=True))
_WEEKDAY_RE = "|".join(WEEKDAYS)

_ISO = re.compile(r"\b(20\d{2})-(\d{2})-(\d{2})\b")
_DAY_MONTH = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTH_RE})\b(?:\s+(20\d{{2}}))?", re.I)
_MONTH_DAY = re.compile(rf"\b({_MONTH_RE})\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(20\d{{2}}))?", re.I)
_NEXT_WEEKDAY = re.compile(rf"\bnext\s+({_WEEKDAY_RE})\b", re.I)
_WEEKDAY = re.compile(rf"\b({_WEEKDAY_RE})\b", re.I)
_TOMORROW = re.compile(r"\btomorrow\b", re.I)
_TODAY = re.compile(r"\b(today|tonight|eod|end of (?:the )?day|close of business|cob)\b", re.I)
_NEXT_WEEK = re.compile(r"\bnext week\b", re.I)
_END_WEEK = re.compile(r"\b(end of (?:the |this )?week|eow)\b", re.I)
_END_MONTH = re.compile(r"\b(end of (?:the |this )?month|eom)\b", re.I)


def _safe_date(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def _next_weekday(today: date, weekday: int) -> date:
    ahead = (weekday - today.weekday()) % 7
    return today + timedelta(days=ahead or 7)


def _infer_year(month: int, day: int, today: date) -> date | None:
    """A date with no year: use this year, or next year if it is clearly in the past."""
    candidate = _safe_date(today.year, month, day)
    if candidate and candidate < today - timedelta(days=30):
        candidate = _safe_date(today.year + 1, month, day)
    return candidate


def find_due(text: str, today: date) -> tuple[date, tuple[int, int]] | None:
    """Find the first due-date phrase in `text`. Returns (date, (start, end)) or None."""
    if m := _ISO.search(text):
        if d := _safe_date(int(m[1]), int(m[2]), int(m[3])):
            return d, m.span()

    if m := _DAY_MONTH.search(text):
        month = MONTHS[m[2].lower()]
        d = _safe_date(int(m[3]), month, int(m[1])) if m[3] else _infer_year(month, int(m[1]), today)
        if d:
            return d, m.span()

    if m := _MONTH_DAY.search(text):
        month = MONTHS[m[1].lower()]
        d = _safe_date(int(m[3]), month, int(m[2])) if m[3] else _infer_year(month, int(m[2]), today)
        if d:
            return d, m.span()

    if m := _TOMORROW.search(text):
        return today + timedelta(days=1), m.span()

    if m := _NEXT_WEEKDAY.search(text):
        monday_next_week = today + timedelta(days=7 - today.weekday())
        return monday_next_week + timedelta(days=WEEKDAYS[m[1].lower()]), m.span()

    if m := _NEXT_WEEK.search(text):
        return today + timedelta(days=7 - today.weekday()), m.span()

    if m := _END_WEEK.search(text):
        if today.weekday() <= 4:
            friday = today + timedelta(days=4 - today.weekday())
        else:  # weekend: the working week has ended, so mean next Friday
            friday = today + timedelta(days=7 - today.weekday() + 4)
        return friday, m.span()

    if m := _END_MONTH.search(text):
        last = calendar.monthrange(today.year, today.month)[1]
        return date(today.year, today.month, last), m.span()

    if m := _TODAY.search(text):
        return today, m.span()

    if m := _WEEKDAY.search(text):
        return _next_weekday(today, WEEKDAYS[m[1].lower()]), m.span()

    return None


def parse_due(text: str, today: date) -> date | None:
    found = find_due(text, today)
    return found[0] if found else None


def parse_iso(value: object) -> date | None:
    """Strictly parse a YYYY-MM-DD string (what we ask the AI to return)."""
    if not isinstance(value, str):
        return None
    m = _ISO.fullmatch(value.strip())
    return _safe_date(int(m[1]), int(m[2]), int(m[3])) if m else None
