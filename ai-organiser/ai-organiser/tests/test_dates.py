from datetime import date

import pytest

from organiser.dates import find_due, parse_due, parse_iso

MON = date(2026, 12, 14)  # a Monday


@pytest.mark.parametrize(
    "text, today, expected",
    [
        ("send it by Friday", MON, date(2026, 12, 18)),
        ("by friday", date(2026, 12, 18), date(2026, 12, 25)),  # said on a Friday -> the next one
        ("next Wednesday", MON, date(2026, 12, 23)),  # Wednesday of the following week
        ("next week", MON, date(2026, 12, 21)),
        ("tomorrow", MON, date(2026, 12, 15)),
        ("before 18 December", MON, date(2026, 12, 18)),
        ("by December 18th", MON, date(2026, 12, 18)),
        ("it expires on 3 January", MON, date(2027, 1, 3)),  # no year, already past -> next year
        ("by 2026-12-21", MON, date(2026, 12, 21)),
        ("end of the month", MON, date(2026, 12, 31)),
        ("EOW", MON, date(2026, 12, 18)),
        ("EOW", date(2026, 12, 19), date(2026, 12, 25)),  # Saturday -> next Friday
        ("EOD", MON, MON),
    ],
)
def test_parse_due(text, today, expected):
    assert parse_due(text, today) == expected


@pytest.mark.parametrize("text", ["we may need more time", "no date here", "see you on 31 February"])
def test_no_false_positives(text):
    assert parse_due(text, MON) is None


def test_parse_iso_is_strict():
    assert parse_iso("2026-12-21") == date(2026, 12, 21)
    assert parse_iso("21/12/2026") is None
    assert parse_iso("2026-13-45") is None
    assert parse_iso(None) is None
