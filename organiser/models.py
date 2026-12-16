from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

PRIORITIES = ("high", "medium", "low")


@dataclass
class ActionItem:
    task: str
    owner: str | None = None
    due: date | None = None
    priority: str = "medium"
    evidence: str = ""
    grounded: bool = True  # is the evidence quote actually present in the note?

    @property
    def flags(self) -> list[str]:
        """Things a human should look at before trusting this item."""
        flags = []
        if not self.grounded:
            flags.append("quote not found in note")
        if not self.owner:
            flags.append("no owner")
        if not self.due:
            flags.append("no due date")
        return flags


@dataclass
class Extraction:
    summary: str
    items: list[ActionItem] = field(default_factory=list)
    mode: str = "offline"  # "gemini" | "anthropic" | "offline"
    warnings: list[str] = field(default_factory=list)
