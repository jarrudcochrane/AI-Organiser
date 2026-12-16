"""SQLite storage. One file, no server, nothing to configure."""
from __future__ import annotations

import difflib
import os
import re
import sqlite3
from datetime import date, datetime

from .models import ActionItem

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    note_date TEXT NOT NULL,
    body TEXT NOT NULL,
    summary TEXT NOT NULL,
    mode TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    task TEXT NOT NULL,
    owner TEXT,
    due TEXT,
    priority TEXT NOT NULL DEFAULT 'medium',
    status TEXT NOT NULL DEFAULT 'open',
    evidence TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    done_at TEXT
);
"""

DUPLICATE_THRESHOLD = 0.85


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


class Store:
    def __init__(self, path: str | None = None):
        self.path = path or os.getenv("ORGANISER_DB", "data/organiser.db")
        if self.path != ":memory:":
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)

    # ---- notes
    def add_note(self, title: str, note_date: date, body: str, summary: str, mode: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO notes (title, note_date, body, summary, mode, created_at) VALUES (?,?,?,?,?,?)",
            (title.strip() or "Untitled note", note_date.isoformat(), body, summary, mode, datetime.now().isoformat(timespec="seconds")),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def list_notes(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT n.*, (SELECT COUNT(*) FROM tasks t WHERE t.note_id = n.id) AS task_count "
            "FROM notes n ORDER BY n.note_date DESC, n.id DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_note(self, note_id: int) -> None:
        self.conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        self.conn.commit()

    # ---- tasks
    def add_tasks(self, note_id: int, items: list[ActionItem]) -> tuple[int, list[str]]:
        """Insert items, skipping near-duplicates of open tasks. Returns (added, skipped task names)."""
        open_tasks = [(r["task"], r["owner"]) for r in self.conn.execute("SELECT task, owner FROM tasks WHERE status = 'open'")]
        added, skipped = 0, []
        for item in items:
            if self._is_duplicate(item, open_tasks):
                skipped.append(item.task)
                continue
            self.conn.execute(
                "INSERT INTO tasks (note_id, task, owner, due, priority, evidence, created_at) VALUES (?,?,?,?,?,?,?)",
                (note_id, item.task, item.owner, item.due.isoformat() if item.due else None, item.priority,
                 item.evidence, datetime.now().isoformat(timespec="seconds")),
            )
            open_tasks.append((item.task, item.owner))
            added += 1
        self.conn.commit()
        return added, skipped

    @staticmethod
    def _is_duplicate(item: ActionItem, existing: list[tuple[str, str | None]]) -> bool:
        for task, owner in existing:
            same_owner = not item.owner or not owner or item.owner.lower() == owner.lower()
            if same_owner and difflib.SequenceMatcher(None, _norm(item.task), _norm(task)).ratio() >= DUPLICATE_THRESHOLD:
                return True
        return False

    def list_tasks(self, status: str | None = None) -> list[dict]:
        sql = ("SELECT t.*, n.title AS note_title FROM tasks t JOIN notes n ON n.id = t.note_id")
        args: tuple = ()
        if status:
            sql += " WHERE t.status = ?"
            args = (status,)
        return [dict(r) for r in self.conn.execute(sql + " ORDER BY t.id", args).fetchall()]

    def set_done(self, task_id: int, done: bool) -> None:
        self.conn.execute(
            "UPDATE tasks SET status = ?, done_at = ? WHERE id = ?",
            ("done" if done else "open", datetime.now().isoformat(timespec="seconds") if done else None, task_id),
        )
        self.conn.commit()

    def update_priority(self, task_id: int, priority: str) -> None:
        self.conn.execute("UPDATE tasks SET priority = ? WHERE id = ?", (priority, task_id))
        self.conn.commit()

    def delete_task(self, task_id: int) -> None:
        self.conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()
