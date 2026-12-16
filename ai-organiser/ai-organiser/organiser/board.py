"""How tasks are grouped and ranked. Pure functions: easy to test, no AI involved."""
from __future__ import annotations

from datetime import date, timedelta

PRIORITY_BONUS = {"high": 25, "medium": 10, "low": 0}
BUCKET_ORDER = ["Overdue", "Today", "This week", "Later", "No date"]


def _due(task: dict) -> date | None:
    return date.fromisoformat(task["due"]) if task.get("due") else None


def bucket(task: dict, today: date) -> str:
    due = _due(task)
    if due is None:
        return "No date"
    if due < today:
        return "Overdue"
    if due == today:
        return "Today"
    if due <= today + timedelta(days=7):
        return "This week"
    return "Later"


def score(task: dict, today: date) -> int:
    """Higher means 'look at this first'. Deadline pressure dominates; priority breaks ties."""
    due = _due(task)
    if due is None:
        urgency = 15
    else:
        days = (due - today).days
        if days < 0:
            urgency = 100 + min(-days, 30)
        elif days == 0:
            urgency = 90
        elif days <= 3:
            urgency = 70
        elif days <= 7:
            urgency = 50
        else:
            urgency = 25
    return urgency + PRIORITY_BONUS.get(task.get("priority", "medium"), 10)


def ranked(tasks: list[dict], today: date) -> list[dict]:
    return sorted(tasks, key=lambda t: (-score(t, today), t.get("due") or "9999", t["id"]))


def top_focus(tasks: list[dict], today: date, n: int = 3) -> list[dict]:
    return ranked([t for t in tasks if t["status"] == "open"], today)[:n]


def grouped(tasks: list[dict], today: date) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {name: [] for name in BUCKET_ORDER}
    for t in ranked([t for t in tasks if t["status"] == "open"], today):
        groups[bucket(t, today)].append(t)
    return groups
