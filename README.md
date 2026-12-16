<a id="top"></a>

<p align="center">
  <img src="docs/assets/banner.svg" width="100%" alt="AI Organiser banner: messy notes become a summary and a ranked list of action items." />
</p>

# AI Organiser

**Paste in messy notes and get back a short summary and a ranked list of action items, with an owner and a due date wherever the notes actually give them.**

AI Organiser is a small Python and Streamlit tool I built for my own day-to-day: meeting notes, voice-note transcripts and emails go in, and every action item ends up in one place instead of being scattered across notes. It works with a free AI key, and it also runs with **no key at all** in an offline mode.

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.10+-123A58?style=for-the-badge&logo=python&logoColor=F5ECDF" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Streamlit-App-123A58?style=for-the-badge&logo=streamlit&logoColor=F5ECDF" alt="Streamlit" />
  <img src="https://img.shields.io/badge/SQLite-Storage-123A58?style=for-the-badge&logo=sqlite&logoColor=F5ECDF" alt="SQLite" />
  <img src="https://img.shields.io/badge/Gemini_or_Claude-Optional-C25924?style=for-the-badge" alt="Gemini or Claude, optional" />
  <img src="https://img.shields.io/badge/pytest-43_tests-C25924?style=for-the-badge&logo=pytest&logoColor=F5ECDF" alt="43 pytest tests" />
  <a href="https://github.com/jarrudcochrane/ai-organiser/actions/workflows/ci.yml"><img src="https://github.com/jarrudcochrane/ai-organiser/actions/workflows/ci.yml/badge.svg?branch=main" alt="GitHub Actions test status" /></a>
</p>

**[🚀 Get started](#run-it) · [✨ Features](#features) · [🔄 How it works](#how-it-works) · [🧪 Tests](#tests) · [🤖 Built with AI](#built-with-ai) · [🧭 Limits](#limits)**

<a id="problem-and-solution"></a>

## 🎯 The problem and the solution

| The problem | The AI Organiser solution |
| :--- | :--- |
| Action items are buried in paragraphs of messy notes and get forgotten. | The AI reads the notes and pulls out each commitment with an owner, due date and priority. |
| AI tools confidently make things up: tasks nobody agreed to, owners nobody named. | Every item must carry a verbatim quote from the notes. If the quote is not in the note, the item is flagged. Missing owners and dates stay empty. |
| "By Friday" and "next week" are easy for a model to get wrong. | All relative-date maths is done in tested code, never by the AI. |
| Tasks from last week's notes disappear from view. | One task list across every note, grouped by deadline, with a **Focus now** list of the top three. |
| A failed AI call should not lose your work. | The app retries once, then falls back to offline rules. |

| 📝 Make sense of notes | 📋 Keep you organised | 🛡️ Check the AI | 🔌 Run anywhere |
| :--- | :--- | :--- | :--- |
| Summary plus action items from any messy text. | One list across all notes, ranked by urgency. | Quote checks, strict dates and a human review step. | Free Gemini key, Claude key, or fully offline. |

---

## 🧭 Table of contents

| Area | Sections |
| :--- | :--- |
| **Overview** | [Problem & solution](#problem-and-solution) · [Screenshots](#screenshots) · [Technology stack](#technology-stack) |
| **Application** | [Features](#features) · [How it works](#how-it-works) · [Data model](#data-model) · [Decisions](#decisions) |
| **Setup & running** | [Run it](#run-it) · [Turn on the AI](#turn-on-the-ai) · [Sample notes](#sample-notes) |
| **Quality** | [Tests](#tests) · [Built with AI](#built-with-ai) · [One place the AI got it wrong](#ai-got-it-wrong) · [Limits](#limits) · [Improvements](#improvements) |
| **Resources** | [Project structure](#project-structure) · [About](#about) |

---

<a id="screenshots"></a>

## 🖼️ Screenshots

<table>
  <tr>
    <td width="50%" valign="top" align="center">
      <img src="docs/assets/review-table.png" width="100%" alt="Figure 1: Summary and the review table of extracted action items." />
      <br /><sub><b>Figure 1: Summary and the review table. Nothing is saved until you approve it.</b></sub>
    </td>
    <td width="50%" valign="top" align="center">
      <img src="docs/assets/tasks.png" width="100%" alt="Figure 2: The Focus now list and tasks grouped by deadline." />
      <br /><sub><b>Figure 2: One task list across all notes, with a Focus now list.</b></sub>
    </td>
  </tr>
</table>

<a id="technology-stack"></a>

## 🛠️ Technology stack

| Technology | Purpose |
| :--- | :--- |
| Python 3.10+ | Everything: extraction, validation, storage and ranking |
| Streamlit | The web interface (tabs, review table, task board) |
| SQLite | Local storage in a single file, nothing to install or host |
| Google Gemini or Anthropic Claude | Optional AI step, called over plain HTTP with `requests` |
| pandas | The editable review table |
| pytest | 43 tests, including a headless end-to-end UI test |
| GitHub Actions | Runs the tests on every push and pull request |

---

<a id="features"></a>

## ✨ Features

### 📝 Make sense of notes

- Paste meeting notes, a voice-note transcript or an email, or load one of the three samples.
- Get a 2-4 sentence summary and a list of action items.
- Each item has a task, an owner, a due date, a priority and the exact words it came from.
- Owners and dates are filled in **only when the text gives them**. Nothing is guessed.

### 🛡️ Checks on every AI output

| Check | What it catches |
| :--- | :--- |
| **Evidence quote** | The AI must copy the words an item came from. If that quote is not found in your note, the item is flagged *quote not found in note*. |
| **Strict dates** | A due date must be `YYYY-MM-DD`. Anything else is dropped with a warning, and relative dates are resolved in code. |
| **Priority allow-list** | Anything other than high, medium or low becomes medium. |
| **Notes as data** | The prompt wraps your notes as data and tells the model to ignore instructions inside them. |
| **Retry and fall back** | Unusable output triggers one retry with the error fed back, then offline rules. An API failure never loses your notes. |
| **Human review** | You edit, untick or add items in a table before anything reaches the database. |

### 📋 Keep you organised

- All action items live in one list across every note.
- Grouped into **Overdue, Today, This week, Later and No date**.
- A **Focus now** list shows the three things to do first.
- Filter by owner and priority, search, tick tasks done, delete, and export to CSV.
- Saving a note that repeats an open task skips the duplicate.

| Rank | Rule |
| :--- | :--- |
| 1 | Deadline pressure decides first: overdue, then today, then within 3 days, within 7 days, later, and no date last. |
| 2 | Priority breaks ties: high, then medium, then low. |
| 3 | No AI is involved in ranking, so it is predictable and tested. |

### 🔌 Offline mode

With no API key the app uses a rule-based extractor. It finds owners (`Sipho will…`, `Name to…`, `@Name`, `(Name)`, `I need to…`), parses dates, and ignores ideas such as "maybe we switch couriers". It is deliberately simple and says so on screen.

---

<a id="how-it-works"></a>

## 🔄 How it works

```mermaid
flowchart TD
    A[Paste notes and pick the note date] --> B{API key set?}
    B -- Yes --> C[AI returns JSON: summary and items with evidence quotes]
    B -- No --> D[Offline rule-based extractor]
    C --> E{Valid JSON?}
    E -- No --> F[Retry once with the error]
    F --> G{Valid now?}
    G -- No --> D
    G -- Yes --> H
    E -- Yes --> H[Validate: dates, priority, quote found in note]
    D --> I[Review table with warning flags]
    H --> I
    I --> J[You edit, untick or add items]
    J --> K[Save to SQLite and skip duplicates]
    K --> L[Task board ranked by urgency]
```

1. **Extract.** The AI is asked for strict JSON. The notes are wrapped as data.
2. **Validate** (`organiser/extract.py`). The JSON is parsed defensively, dates are re-checked, and each evidence quote is searched for in your note.
3. **Review.** A table shows ⚠ flags (*no owner*, *no due date*, *quote not found in note*) and you decide what is saved.
4. **Rank** (`organiser/board.py`). A plain scoring function orders the open tasks.

### Date conventions

"Friday" is genuinely ambiguous, so the rules are written down in `organiser/dates.py` and covered by tests.

| Phrase | Resolves to |
| :--- | :--- |
| `Friday`, `by Friday` | The next Friday strictly after the note date |
| `next Friday` | The Friday of the following calendar week |
| `next week` | The Monday of the following calendar week |
| `tomorrow`, `today`, `EOD` | The note date plus 1 day, or the note date |
| `end of week`, `EOW` | This week's Friday (next week's if the note is written on a weekend) |
| `3 January` with no year | That date this year, or next year if it has clearly passed |

<a id="data-model"></a>

## 🗃️ Data model

```mermaid
erDiagram
    NOTES ||--o{ TASKS : produces

    NOTES {
        int id PK
        string title
        string note_date
        string body
        string summary
        string mode
        string created_at
    }
    TASKS {
        int id PK
        int note_id FK
        string task
        string owner
        string due
        string priority
        string status
        string evidence
        string created_at
        string done_at
    }
```

Deleting a note also deletes its tasks (cascade delete). Duplicates are matched per owner against **open** tasks only: the same sentence for two different people is kept, and a finished task does not block a new one.

---

<a id="decisions"></a>

## 🧠 Decisions I made, and why

| Decision | Why |
| :--- | :--- |
| **The AI never does date maths** | Models are confidently wrong about "next Friday". The AI gets today's date and returns ISO dates, but all relative-date logic lives in tested code. |
| **Evidence quotes as a hallucination check** | Asking for the exact source words is cheap, and checking they exist is a string search. It turns "trust the AI" into "verify the AI" for the failure that matters most. |
| **Never invent owners or dates** | An unowned task is honest. A wrongly owned one gets someone blamed. |
| **Human review before saving** | I would not want a model silently writing to my own task list. |
| **Works with no API key** | "It must run" matters more than a nicer summary. |
| **Plain HTTP instead of provider SDKs** | One small dependency, two providers behind one function, nothing to keep in sync. |
| **SQLite and Streamlit** | One file, nothing to host, and a UI I could build and test inside the time budget. A simple tool that works beats an ambitious one that does not. |

---

<a id="run-it"></a>

## 🚀 Run it

Needs Python 3.10 or newer.

### 1. Clone the repository

```bash
git clone https://github.com/jarrudcochrane/ai-organiser.git
cd ai-organiser
```

### 2. Install the dependencies

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Start the app

```bash
streamlit run app.py
```

Open the link Streamlit prints (usually http://localhost:8501). Pick a sample from the **Try a sample** dropdown and press **Process notes**. That works immediately in offline mode.

<a id="turn-on-the-ai"></a>

### 🔑 Turn on the AI (optional)

Keys are read from environment variables only. They are never written to a file in this repository, and `.env` is git-ignored.

| Provider | Get a key | Set it (macOS / Linux) | Set it (Windows PowerShell) |
| :--- | :--- | :--- | :--- |
| **Google Gemini** (free tier) | https://aistudio.google.com/apikey | `export GEMINI_API_KEY="your-key"` | `$env:GEMINI_API_KEY="your-key"` |
| **Anthropic Claude** | https://console.anthropic.com | `export ANTHROPIC_API_KEY="your-key"` | `$env:ANTHROPIC_API_KEY="your-key"` |

Then run `streamlit run app.py` again. The sidebar shows which provider is active. `.env.example` lists every setting: model names, forcing a provider, and the database path.

<a id="sample-notes"></a>

### 📂 Sample notes

The `samples/` folder holds three deliberately different notes. They are also what the tests run against.

| File | Style | What it checks |
| :--- | :--- | :--- |
| `01_weekly_standup.txt` | Bulleted meeting notes | Owners in different formats (`Name will`, `Name to`, `(Name)`, `Name and Name`), "by Friday", "before 18 December", and an *urgent* flag on the line after a task |
| `02_voice_note_transcript.txt` | Rambling first-person transcript | "I need to" becomes owner *Me*, "tomorrow", a date with no year, and an idea (*"maybe switch couriers"*) that must **not** become a task |
| `03_client_call_summary.txt` | Call summary with numbered next steps | Items with **no owner** stay unowned, an `@mention`, and an ISO date |

---

<a id="tests"></a>

## 🧪 Tests

```bash
pytest -q
```

**43 tests**, no network or key needed. They also run in GitHub Actions (`.github/workflows/ci.yml`) on every push and pull request.

| File | Tests | What it checks |
| :--- | :---: | :--- |
| `test_dates.py` | 17 | Every date convention, weekend and year-rollover edge cases, strict ISO parsing, no false positives |
| `test_extract.py` | 18 | The three sample notes, valid and invalid AI output, a **hallucinated quote** being flagged, bad dates and priorities, retry then success, provider failure falling back to offline, prompt-injection framing |
| `test_store_and_board.py` | 7 | Duplicate detection per owner, completed tasks not blocking new ones, cascade delete, bucket boundaries, focus ranking |
| `test_app.py` | 1 | Headless end-to-end run: load a sample, process, save, tick a task, save again and skip the duplicates |

The AI path is tested with mocked provider responses (valid, garbage, hallucinated quote, bad date, provider error, prompt injection), not against a live model on every run. Models change, and the validation layer exists because of that.

---

<a id="built-with-ai"></a>

## 🤖 How I used AI to build this

I built it with Claude as a pair programmer, working in short loops: I described the brief and the behaviour I wanted, Claude drafted a module and ran it against the sample notes, and I read the output and pushed back.

| Stage | How AI helped |
| :--- | :--- |
| **Design** | Talked through the pipeline and the "do not trust the AI" checks (evidence quotes, strict dates, review step) before writing code. |
| **Code** | Claude wrote the first version of each module and its tests. I chose the scope and the trade-offs above. |
| **Prompt** | Iterated on the extraction prompt: strict JSON shape, "never invent", verbatim evidence, notes as data. |
| **Testing** | Claude drove the Streamlit UI headlessly (`streamlit.testing`) to find bugs a click-through would hit. That flow is now `tests/test_app.py`. |

<a id="ai-got-it-wrong"></a>

## 🐛 One place the AI got it wrong

The first offline extractor **passed every test I had written and still produced wrong results**. I only saw it by reading its output on the sample notes.

| What went wrong | Example |
| :--- | :--- |
| It treated the phrase *"to do"* as a sign of an action item. | The voice-note sentence *"…just an idea for now, nothing to do yet"* became a task. |
| `Nice to` looked like `Name to`. | *"Nice to have: update the footer links"* produced an owner called **Nice**. |
| The summary started with the attendee list. | *"Attendees: Thandi, Sipho…"* became the first sentence. |
| Urgency was lost across sentences. | *"This is blocking the launch, so it is urgent"* sat in the sentence after the task, so the task stayed medium. |

**What I did:** removed the noisy cues (`to do`, `due`), added a stop-list of capitalised words that are not names, built summaries from prose only, and made priority look at the whole bullet. Then I added a regression test, `assert not any("courier" in i.task.lower() ...)`, so the courier idea can never become a task again.

Two smaller ones were caught by running the app: a test the AI wrote ended in `... or True`, so it could never fail (deleted), and the Focus list and the date groups showed the same task twice with identical widget keys, which crashed Streamlit (keys are now namespaced per section).

---

<a id="limits"></a>

## 🧭 Limits

- **Offline mode only catches explicit commitments.** It misses soft ones such as *"maybe look at single sign-on later"*. That is why it is labelled as the fallback.
- **"May" as a month is ambiguous.** *"We may 5 times try"* is a known false positive for the date parser.
- **Your notes are sent to the AI provider** when a key is set. Free and paid tiers can have different data-use terms, so check them before pasting anything sensitive, or switch on **Offline mode** in the sidebar.
- **Single user, no login.** Dates use the machine's clock and ignore time zones.

<a id="improvements"></a>

## 🔭 What I would improve with more time

| # | Improvement |
| :---: | :--- |
| 1 | A small **evaluation set** of real notes with hand-labelled answers, scored on every model or prompt change, to measure precision and recall instead of eyeballing. |
| 2 | **Smarter duplicate detection** with embeddings, so "Email the venue" and "Message the venue about the booking" match. |
| 3 | **Edit tasks in place** on the board, plus recurring tasks and snooze. |
| 4 | **Voice input:** record or upload audio and transcribe it, since transcripts are the messiest case. |
| 5 | **Calendar export** (`.ics`) and a daily digest of what is due. |
| 6 | **Owner handling:** map nicknames and pronouns to people, and add a "my tasks" view. |
| 7 | **Deploy it** (Streamlit Community Cloud) with per-user storage and login. |

---

<a id="project-structure"></a>

## 🗂️ Project structure

```text
├── 📁 .github/workflows/
│   └── ⚙️ ci.yml
├── 📁 docs/assets/
│   ├── 🖼️ banner.svg
│   ├── 🖼️ review-table.png
│   └── 🖼️ tasks.png
├── 📁 organiser/
│   ├── 📄 board.py            grouping and "focus now" ranking
│   ├── 📄 dates.py            deterministic relative-date parsing
│   ├── 📄 db.py               SQLite storage and duplicate detection
│   ├── 📄 extract.py          prompt, validation, offline extractor, fallback
│   ├── 📄 models.py           ActionItem and Extraction
│   └── 📄 providers.py        Gemini and Anthropic over plain HTTP
├── 📁 samples/
│   ├── 📝 01_weekly_standup.txt
│   ├── 📝 02_voice_note_transcript.txt
│   └── 📝 03_client_call_summary.txt
├── 📁 tests/
│   ├── 🧪 test_app.py
│   ├── 🧪 test_dates.py
│   ├── 🧪 test_extract.py
│   └── 🧪 test_store_and_board.py
├── 📄 app.py                  Streamlit interface
├── ⚙️ .env.example
├── ⚙️ .gitignore
├── ⚙️ pytest.ini
├── ⚙️ requirements.txt
└── 📝 README.md
```

<a id="about"></a>

## 👤 About

| Author | Year | Origin |
| :--- | :---: | :--- |
| **Jarrud Frederick Cochrane** | 2026 | Built as the mini project for The Innoverse Junior Developer application. |

[↑ Back to top](#top)
