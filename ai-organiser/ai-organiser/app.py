"""AI Organiser: paste messy notes, get a summary and action items, keep them all in one place."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from organiser import board, extract, providers
from organiser.db import Store
from organiser.models import PRIORITIES, ActionItem

SAMPLES_DIR = Path(__file__).parent / "samples"
PRIORITY_ICON = {"high": "🔴", "medium": "🟡", "low": "🟢"}

st.set_page_config(page_title="AI Organiser", page_icon="✅", layout="wide")


@st.cache_resource
def get_store() -> Store:
    return Store()


store = get_store()
today = date.today()


def load_sample() -> None:
    choice = st.session_state.get("sample_choice")
    if choice and choice != "(none)":
        meta, body = extract.split_header((SAMPLES_DIR / choice).read_text())
        st.session_state["note_text"] = body
        st.session_state["note_title"] = meta.get("title", "")
        if "date" in meta:
            st.session_state["note_date"] = date.fromisoformat(meta["date"])
        st.session_state.pop("pending", None)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.title("✅ AI Organiser")
    force_offline = st.toggle("Offline mode (no AI call)", value=False,
                              help="Uses simple rules instead of an AI model. Nothing leaves your machine.")
    provider = providers.active_provider(force_offline)
    if provider == "offline":
        st.info("Running **offline**: rule-based extraction. Set `GEMINI_API_KEY` or `ANTHROPIC_API_KEY` for AI summaries.")
    else:
        st.success(f"AI provider: **{provider}**")
    st.caption(f"Today: {today:%A, %d %B %Y}")
    st.caption("Your notes and tasks are stored locally in a SQLite file.")

tab_add, tab_tasks, tab_notes = st.tabs(["📝 Add notes", "📋 My tasks", "🗂 Past notes"])

# ------------------------------------------------------------------ add notes
with tab_add:
    if st.session_state.pop("reset_form", False):
        st.session_state["note_text"] = ""
        st.session_state["note_title"] = ""
        st.session_state["sample_choice"] = "(none)"
    st.subheader("Paste messy notes")
    st.selectbox("Try a sample", ["(none)"] + sorted(p.name for p in SAMPLES_DIR.glob("*.txt")),
                 key="sample_choice", on_change=load_sample)
    c1, c2 = st.columns([3, 1])
    title = c1.text_input("Title", key="note_title", placeholder="e.g. Weekly standup")
    note_date = c2.date_input("Note date", key="note_date", value=today,
                              help="Used to work out 'Friday', 'tomorrow', 'next week'.")
    text = st.text_area("Notes, transcript or email", key="note_text", height=240,
                        placeholder="Paste meeting notes, a voice-note transcript, anything messy...")

    if st.button("Process notes", type="primary", disabled=not text.strip()):
        with st.spinner("Reading your notes..."):
            result = extract.process_note(text, note_date, force_offline=force_offline)
        st.session_state["pending"] = {"title": title, "date": note_date, "text": text, "result": result}

    pending = st.session_state.get("pending")
    if pending:
        result = pending["result"]
        st.divider()
        st.markdown("#### Summary")
        st.write(result.summary)
        for w in result.warnings:
            st.warning(w)

        st.markdown("#### Action items — review before saving")
        st.caption("You are the final check. Fix anything wrong, untick anything that is not a real action. "
                   "⚠ marks things the app could not verify.")
        if not result.items:
            st.info("No action items found in these notes.")
        df = pd.DataFrame(
            [
                {
                    "Save": True,
                    "Task": i.task,
                    "Owner": i.owner or "",
                    "Due": i.due,
                    "Priority": i.priority,
                    "⚠ Check": ", ".join(i.flags),
                    "Evidence from your notes": i.evidence,
                }
                for i in result.items
            ]
        )
        edited = st.data_editor(
            df, hide_index=True, width="stretch", num_rows="dynamic", key="review_table",
            column_config={
                "Save": st.column_config.CheckboxColumn(width="small"),
                "Due": st.column_config.DateColumn(format="ddd D MMM YYYY"),
                "Priority": st.column_config.SelectboxColumn(options=list(PRIORITIES), required=True),
                "⚠ Check": st.column_config.TextColumn(disabled=True),
                "Evidence from your notes": st.column_config.TextColumn(disabled=True, width="large"),
            },
        )
        if st.button("Save notes and tasks", type="primary"):
            items = []
            for _, row in edited.iterrows():
                if not row.get("Save") or not str(row.get("Task") or "").strip():
                    continue
                due = row.get("Due")
                items.append(ActionItem(
                    task=str(row["Task"]).strip(),
                    owner=str(row.get("Owner") or "").strip() or None,
                    due=None if pd.isna(due) else pd.Timestamp(due).date(),
                    priority=row.get("Priority") if row.get("Priority") in PRIORITIES else "medium",
                    evidence=str(row.get("Evidence from your notes") or ""),
                ))
            note_id = store.add_note(pending["title"] or "Untitled note", pending["date"], pending["text"],
                                     result.summary, result.mode)
            added, skipped = store.add_tasks(note_id, items)
            st.session_state.pop("pending")
            st.session_state["flash"] = f"Saved. {added} task(s) added." + (
                f" Skipped {len(skipped)} duplicate(s): {', '.join(skipped)}." if skipped else "")
            st.session_state["reset_form"] = True  # cleared at the top of the next run, before the widgets exist
            st.rerun()

    if flash := st.session_state.pop("flash", None):
        st.success(flash + " See them in **My tasks**.")


# ------------------------------------------------------------------ tasks
def toggle_done(task_id: int, key: str) -> None:
    store.set_done(task_id, st.session_state[key])


def render_task(t: dict, section: str) -> None:
    """`section` keeps widget keys unique: the same task can show in Focus and in its date group."""
    cols = st.columns([0.6, 6, 1.6, 1.8, 0.8])
    key = f"done_{section}_{t['id']}"
    cols[0].checkbox("done", key=key, value=t["status"] == "done",
                     label_visibility="collapsed", on_change=toggle_done, args=(t["id"], key))
    meta = " · ".join(x for x in [t["note_title"]] if x)
    cols[1].markdown(f"{PRIORITY_ICON.get(t['priority'], '')} **{t['task']}**  \n<small>{meta}</small>",
                     unsafe_allow_html=True)
    cols[2].markdown(f"👤 {t['owner']}" if t["owner"] else "<small>no owner</small>", unsafe_allow_html=True)
    if t["due"]:
        d = date.fromisoformat(t["due"])
        cols[3].markdown(f"📅 {d:%a %d %b}" + (f" ({(today - d).days}d late)" if d < today and t["status"] == "open" else ""))
    else:
        cols[3].markdown("<small>no date</small>", unsafe_allow_html=True)
    if cols[4].button("🗑", key=f"del_{section}_{t['id']}", help="Delete this task"):
        store.delete_task(t["id"])
        st.rerun()


with tab_tasks:
    all_tasks = store.list_tasks()
    open_tasks = [t for t in all_tasks if t["status"] == "open"]
    if not all_tasks:
        st.info("No tasks yet. Add some notes first. Try one of the samples.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        groups = board.grouped(all_tasks, today)
        m1.metric("Open", len(open_tasks))
        m2.metric("Overdue", len(groups["Overdue"]))
        m3.metric("Due today", len(groups["Today"]))
        m4.metric("Done", len(all_tasks) - len(open_tasks))

        focus = board.top_focus(all_tasks, today, 3)
        if focus:
            st.markdown("### 🎯 Focus now")
            st.caption("Ranked by deadline pressure first, then priority.")
            for t in focus:
                render_task(t, "focus")

        st.divider()
        f1, f2, f3 = st.columns([2, 2, 3])
        owners = sorted({t["owner"] for t in all_tasks if t["owner"]})
        owner_filter = f1.multiselect("Owner", owners)
        prio_filter = f2.multiselect("Priority", list(PRIORITIES))
        query = f3.text_input("Search", placeholder="Search tasks...")

        def keep(t: dict) -> bool:
            return ((not owner_filter or t["owner"] in owner_filter)
                    and (not prio_filter or t["priority"] in prio_filter)
                    and (not query or query.lower() in t["task"].lower()))

        filtered = [t for t in all_tasks if keep(t)]
        for name, items in board.grouped(filtered, today).items():
            if items:
                st.markdown(f"#### {name} ({len(items)})")
                for t in items:
                    render_task(t, name)

        done = [t for t in filtered if t["status"] == "done"]
        if done:
            with st.expander(f"✅ Done ({len(done)})"):
                for t in done:
                    render_task(t, "done")

        csv = pd.DataFrame(all_tasks)[["task", "owner", "due", "priority", "status", "note_title"]].to_csv(index=False)
        st.download_button("⬇ Export all tasks (CSV)", csv, file_name="tasks.csv", mime="text/csv")

# ------------------------------------------------------------------ notes
with tab_notes:
    notes = store.list_notes()
    if not notes:
        st.info("Nothing saved yet.")
    for n in notes:
        with st.expander(f"{n['note_date']} · {n['title']} · {n['task_count']} task(s) · {n['mode']}"):
            st.markdown("**Summary**")
            st.write(n["summary"])
            st.markdown("**Original notes**")
            st.text(n["body"])
            if st.button("Delete this note and its tasks", key=f"delnote_{n['id']}"):
                store.delete_note(n["id"])
                st.rerun()
