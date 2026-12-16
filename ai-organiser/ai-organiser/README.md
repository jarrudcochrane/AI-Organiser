# AI Organiser

Paste in messy notes (meeting notes, a voice-note transcript, an email) and get back a short **summary** and a list of **action items** with an owner and a due date *where the notes actually give them*. Every action item lands in one place, ranked by what needs attention first, so nothing gets lost between notes.

> Built for The Innoverse Junior Developer mini project. Python, Streamlit, SQLite. Runs with a free AI key **or with no key at all**.

## What it does

| | |
|---|---|
| **Make sense of notes** | Summary plus action items (task, owner, due date, priority) from any messy text |
| **Keep you organised** | One task list across all notes, grouped into *Overdue / Today / This week / Later / No date*, with a **Focus now** list of the 3 things to do first |
| **Check the AI's work** | Every item carries a verbatim quote from your notes. If the AI's quote can't be found in the note, the item is flagged instead of trusted |
| **You stay in control** | A review table sits between the AI and the database: edit, untick or add items before anything is saved |
| **No double-ups** | Saving a note that repeats an open task skips the duplicate |
| **Works offline** | No key? A rule-based extractor runs locally, so the app always runs |

## Run it

Needs Python 3.10+.

```bash
git clone <this repo>
cd ai-organiser
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open the link Streamlit prints (usually http://localhost:8501), pick a sample from the **Try a sample** dropdown, and press **Process notes**. That works immediately in offline mode.

### Turn on the AI (optional)

Keys are read from environment variables only. They are never written to a file in this repo.

```bash
# Option A - Google Gemini, free tier: https://aistudio.google.com/apikey
export GEMINI_API_KEY="your-key"

# Option B - Anthropic Claude
export ANTHROPIC_API_KEY="your-key"

streamlit run app.py
```

The sidebar shows which provider is active. `.env.example` lists every setting (model names, forcing a provider, database path). On Windows PowerShell use `$env:GEMINI_API_KEY="your-key"`.

### Run the tests

```bash
pytest -q
```

43 tests, no network or key needed. They run in GitHub Actions on every push (`.github/workflows/ci.yml`).

## Try it on the three sample notes

The `samples/` folder holds three deliberately different notes. They are also what the tests run against.

| File | Style | What it checks |
|---|---|---|
| `01_weekly_standup.txt` | Bulleted meeting notes | Owners in different formats (`Name will`, `Name to`, `(Name)`, `Name and Name`), "by Friday", "before 18 December", an *urgent* flag on the line after the task |
| `02_voice_note_transcript.txt` | Rambling first-person transcript, no punctuation discipline | "I need to" becomes owner *Me*, "tomorrow", a date with no year, and an idea (*"maybe switch couriers"*) that must **not** become a task |
| `03_client_call_summary.txt` | Call summary with numbered next steps | Items with **no owner** stay unowned instead of having one invented, an `@mention`, an ISO date |

## How it works

```
 notes ──► AI (Gemini / Claude)  ──┐
                                   ├─► validate ──► review table ──► SQLite ──► task board
 notes ──► offline rules ──────────┘   (code)        (you)                      (ranked)
              ▲ also the fallback if the AI call fails or returns junk
```

1. **Extract.** The AI is asked for strict JSON: summary, and items with task, owner, due, priority and a verbatim `evidence` quote. The notes are wrapped as data, and the system prompt tells the model to ignore instructions inside them.
2. **Validate (`organiser/extract.py`).** The JSON is parsed defensively (markdown fences, stray prose). Dates must be `YYYY-MM-DD` or they are dropped with a warning. Unknown priorities become `medium`. The evidence quote is searched for in the original note. If the response is unusable the app retries once with the error fed back, then falls back to offline rules, so a failed API call never loses your notes.
3. **Review.** You see the table with ⚠ flags (*no owner*, *no due date*, *quote not found in note*) and decide what is saved.
4. **Rank (`organiser/board.py`).** A plain scoring function: deadline pressure first (overdue > today > 3 days > 7 days > later > none), then priority as a tiebreaker. No AI is involved in ranking, so it is predictable and tested.

## Decisions I made, and why

- **The AI never does date maths.** Models are confidently wrong about "next Friday". The AI is told today's date and returns an ISO date, but all relative-date logic lives in `organiser/dates.py`, with written-down conventions (*"Friday"* = the next Friday after the note date; *"next Friday"* = the Friday of the following week) and tests for them. The offline extractor uses the same code.
- **Evidence quotes as a hallucination check.** Asking for the exact words an item came from is cheap, and checking that they exist in the note is a string search. It turns "trust the AI" into "verify the AI" for the failure that matters most: tasks nobody agreed to.
- **Never invent owners or dates.** The prompt says so, and the UI makes a missing owner or date visible rather than filling it. An unowned task is honest; a wrongly owned one gets someone blamed.
- **Human review before saving.** The organiser is something I would use daily, and I would not want a model silently writing to my task list.
- **Works with no API key.** "It must run" matters more than a nicer summary. The offline mode is simple on purpose and says so on screen.
- **Plain HTTP (`requests`) instead of provider SDKs.** One small dependency, two providers behind one function, nothing to keep in sync.
- **SQLite and Streamlit.** One file, nothing to install or host, and a UI I could build and test in the time budget. A simple tool that works beats an ambitious one that doesn't.
- **Duplicates are matched per owner, on open tasks only.** The same sentence for two different people is kept; a finished task doesn't block a new one.

## How I used AI to build this

I built it with Claude as a pair programmer, working in short loops: I described the brief and the behaviour I wanted, Claude drafted a module, ran it against the sample notes, and I read the output and pushed back.

- **Design:** talked through the pipeline and the "don't trust the AI" checks (evidence quotes, strict date parsing, review step) before writing code.
- **Code:** Claude wrote the first version of each module and the tests. I chose the scope and the trade-offs above.
- **Testing:** Claude wrote the tests and drove the Streamlit UI headlessly (`streamlit.testing`) to find bugs a human click-through would hit. The same flow is now `tests/test_app.py`.
- **Prompt:** the extraction prompt was iterated on: strict JSON shape, "never invent", verbatim evidence, notes-as-data.

## One place the AI got it wrong

The first offline extractor passed every test I had written and still produced wrong results, which I only saw by **reading its output on the sample notes**.

- It treated the phrase *"to do"* as a sign of an action item. So the voice-note sentence *"we might switch couriers at some point but that is just an idea for now, nothing to do yet"* became a task. The words "nothing to do yet" literally contain the cue.
- *"Nice to have: update the footer links"* produced an owner called **Nice**, because `Nice to` looks like `Name to`.
- The summary began with the `Attendees:` line, and a task's urgency was lost when *"This is urgent"* sat in the next sentence of the same bullet.

**What I did:** removed the noisy cues (`to do`, `due`), added a stop-list of capitalised words that are not names, built summaries from prose only, and made priority look at the whole bullet. Then I added a regression test, `assert not any("courier" in i.task.lower() ...)`, so the courier idea can never become a task again.

Two smaller ones caught by running the app: a test the AI wrote ended in `... or True`, so it could never fail (deleted), and the Focus list and date groups showed the same task twice with identical widget keys, which crashed Streamlit (keys are now namespaced per section).

## Limits (what it does not do)

- **Offline mode only catches explicit commitments.** It misses soft ones such as *"maybe look at single sign-on later"*. That is why it is labelled as the fallback.
- `may` as a month is ambiguous: *"we may 5 times try"* is a known false positive for the date parser.
- **Your notes are sent to the AI provider** when a key is set. Free tiers and paid tiers can have different data-use terms, so check them before pasting anything sensitive, or switch on **Offline mode** in the sidebar.
- The AI path is tested with mocked responses (valid, garbage, hallucinated quote, bad date, provider error, prompt injection), not against a live model on every run. Models change; the validation layer exists because of that.
- Single user, no login. Dates use the machine's clock and no time zones.

## What I would improve with more time

1. **A small evaluation set** of real notes with hand-labelled answers, scored on every model or prompt change, to measure precision and recall instead of eyeballing.
2. **Smarter duplicate detection** using embeddings, so "Email the venue" and "Message the venue about the booking" match.
3. **Edit tasks in place** on the board, plus recurring tasks and snooze.
4. **Voice input:** record or upload audio and transcribe it, since the transcript case is the messiest.
5. **Calendar export** (`.ics`) and a daily digest message of what is due.
6. **Owner handling:** map nicknames and pronouns to people, and add a "my tasks" view.
7. **Deploy** it (Streamlit Community Cloud) with per-user storage and login.

## Project layout

```
app.py                  Streamlit interface
organiser/
  extract.py            prompt, JSON validation, offline extractor, fallback logic
  dates.py              deterministic relative-date parsing
  providers.py          Gemini and Anthropic over plain HTTP
  db.py                 SQLite storage and duplicate detection
  board.py              grouping and "focus now" ranking
  models.py             ActionItem / Extraction
samples/                three different notes, also used by the tests
tests/                  43 tests, including a headless UI test
.github/workflows/      CI
```
