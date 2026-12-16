"""End-to-end UI smoke test: load a sample, process it, save it, tick a task, save it again."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")


def click(at, label):
    [b for b in at.button if b.label == label][0].click().run()
    assert not at.exception, at.exception


def test_full_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("ORGANISER_DB", str(tmp_path / "t.db"))
    for key in ("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "AI_PROVIDER"):
        monkeypatch.delenv(key, raising=False)

    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception, at.exception

    at.selectbox(key="sample_choice").select("01_weekly_standup.txt").run()
    assert "staging site" in at.text_area(key="note_text").value

    click(at, "Process notes")
    click(at, "Save notes and tasks")
    assert "5 task(s) added" in at.success[-1].value

    metrics = dict((m.label, m.value) for m in at.metric)
    assert metrics["Open"] == "5"

    [c for c in at.checkbox if c.key.startswith("done_focus_")][0].check().run()
    assert dict((m.label, m.value) for m in at.metric)["Done"] == "1"

    # same sample again: the 4 still-open tasks are recognised as duplicates, the completed one is re-added
    at.selectbox(key="sample_choice").select("01_weekly_standup.txt").run()
    click(at, "Process notes")
    click(at, "Save notes and tasks")
    assert "Skipped 4 duplicate(s)" in at.success[-1].value
