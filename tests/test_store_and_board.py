from datetime import date

from organiser import board
from organiser.db import Store
from organiser.models import ActionItem

TODAY = date(2026, 12, 14)


def make_store():
    return Store(":memory:")


def test_add_and_complete_tasks():
    s = make_store()
    nid = s.add_note("Standup", TODAY, "body", "summary", "offline")
    added, skipped = s.add_tasks(nid, [ActionItem("Send quote", "Thandi", date(2026, 12, 18), "high", "q")])
    assert (added, skipped) == (1, [])
    task = s.list_tasks("open")[0]
    s.set_done(task["id"], True)
    assert s.list_tasks("open") == [] and s.list_tasks("done")[0]["done_at"]
    s.set_done(task["id"], False)
    assert len(s.list_tasks("open")) == 1


def test_duplicates_across_notes_are_skipped():
    s = make_store()
    n1 = s.add_note("Mon", TODAY, "b", "s", "offline")
    s.add_tasks(n1, [ActionItem("Send the updated quote to Acme", "Thandi")])
    n2 = s.add_note("Tue", TODAY, "b", "s", "offline")
    added, skipped = s.add_tasks(n2, [
        ActionItem("Send updated quote to Acme", "Thandi"),   # near-duplicate
        ActionItem("Send updated quote to Acme", "Sipho"),    # same words, different person: keep
        ActionItem("Book the venue", "Lerato"),
    ])
    assert added == 2 and skipped == ["Send updated quote to Acme"]


def test_completed_tasks_do_not_block_new_identical_ones():
    s = make_store()
    n = s.add_note("Mon", TODAY, "b", "s", "offline")
    s.add_tasks(n, [ActionItem("Pay the deposit")])
    s.set_done(s.list_tasks()[0]["id"], True)
    assert s.add_tasks(n, [ActionItem("Pay the deposit")])[0] == 1


def test_deleting_a_note_removes_its_tasks():
    s = make_store()
    n = s.add_note("Mon", TODAY, "b", "s", "offline")
    s.add_tasks(n, [ActionItem("Do a thing today")])
    s.delete_note(n)
    assert s.list_tasks() == []


def task(id_, due=None, priority="medium", status="open"):
    return {"id": id_, "due": due, "priority": priority, "status": status}


def test_buckets():
    assert board.bucket(task(1, "2026-12-13"), TODAY) == "Overdue"
    assert board.bucket(task(1, "2026-12-14"), TODAY) == "Today"
    assert board.bucket(task(1, "2026-12-21"), TODAY) == "This week"
    assert board.bucket(task(1, "2026-12-22"), TODAY) == "Later"
    assert board.bucket(task(1), TODAY) == "No date"


def test_focus_ranking():
    tasks = [
        task(1, None, "high"),
        task(2, "2026-12-30", "high"),
        task(3, "2026-12-16", "low"),
        task(4, "2026-12-10", "low"),   # overdue beats everything
        task(5, "2026-12-14", "medium"),
        task(6, "2026-12-14", "high", status="done"),  # done tasks never appear
    ]
    assert [t["id"] for t in board.top_focus(tasks, TODAY, 4)] == [4, 5, 3, 2]
    assert 6 not in [t["id"] for t in board.top_focus(tasks, TODAY, 10)]


def test_grouped_only_contains_open_tasks():
    g = board.grouped([task(1, "2026-12-14"), task(2, "2026-12-14", status="done")], TODAY)
    assert [t["id"] for t in g["Today"]] == [1]
