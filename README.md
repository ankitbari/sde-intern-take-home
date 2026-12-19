# Alcovia SDE Intern Take‑Home: Tool Layer

## Overview
This repository implements the **tool layer** for the Alcovia AI assistant. The layer exposes eight tools via HTTP (`POST /tools/<name>`), a tool‑catalog endpoint (`GET /tools`), and a reset endpoint (`POST /reset`). All data lives in the `data/` folder and is synthetic.

## Folder Structure
```
.
├── ASSIGNMENT.md
├── data/                     # synthetic data files (provided)
│   ├── coaches.json
│   ├── faqs.json
│   ├── progress_logs.json
│   ├── roadmaps.json
│   ├── sample_calls.json
│   ├── sessions.json
│   ├── students.json
│   └── parents.json
├── endpoints/                # Flask app and route handlers
│   └── app.py
├── tools/                    # independent tool modules
│   ├── __init__.py
│   ├── data.py               # shared data loads & helpers
│   ├── list_students.py
│   ├── get_roadmap.py
│   ├── list_sessions.py
│   ├── get_progress.py
│   ├── search_faqs.py
│   ├── reschedule_session.py
│   ├── escalate_to_coach.py
│   └── log_feedback.py
├── actions_log.jsonl         # append‑only log of actions (created at start)
└── README.md
```

## How to Run
1. **Install dependencies** (Flask is needed):
   ```bash
   pip install flask
   ```
2. **Start the service**:
   ```bash
   python endpoints/app.py
   ```
   The server listens on `0.0.0.0:5000`. You can test with `curl` or Postman.

3. **Endpoints**
   - `POST /tools/<tool_name>` – call a tool (see below)
   - `GET /tools` – returns tool descriptions and JSON schemas
   - `POST /reset` – restores the original data set and clears the action log

## Data Observations (used for privacy & error handling)
| File | Key observations |
|------|------------------|
| `students.json` | 15 students, each has `coach_id`, `parent_ids` (may be multiple), `grade`, `status` (`active` or `paused`). Some names have leading/trailing spaces (`" aarav khanna"`). |
| `coaches.json` | 3 coaches (C01‑C03), each with `student_ids` list. |
| `parents.json` | 15 parents, each may be linked to one or more students. |
| `roadmaps.json` | Goals & milestones per student; `updated_at` is `2026‑12‑01`. |
| `sessions.json` | Sessions have `start` timestamps in ISO 8601 with `+05:30` timezone; status can be `scheduled`, `completed`, `cancelled`. Some sessions contain internal notes that must **not** be exposed to callers (privacy). |
| `progress_logs.json` | Dated entries per student; dates are `YYYY‑MM‑DD` but a few use `DD/MM/YYYY` format (e.g., `"17/12/2026"`). The tool normalises these to `YYYY‑MM‑DD` for filtering. |
| `faqs.json` | 24 FAQ entries with `category`, `audience`, `updated_at`. |
| `meta.json` | `"now": "2026-12-21T10:00:00+05:30"` – all tools must treat this as the current time; do not use the system clock. |

### Privacy (non‑negotiable)
- A **teen** caller may only act on their own `student_id`.
- A **parent** may only act on students listed in their `parent_ids`.
- A **coach** may only act on students assigned to them via `coach_id`.
- If a caller tries to access data they are not permitted to see, the tool returns `error.code: "forbidden"`.

### Error codes (as specified)
| Code | Meaning |
|------|---------|
| `invalid_request` | Missing or malformed arguments |
| `not_found` | Requested resource (student, session, roadmap) does not exist |
| `forbidden` | Caller not authorised for the requested student/entity |
| `needs_clarification` | (reserved) – not used in current implementation; tools return a clear message instead |

## Tool Implementations

| Tool | Arguments | What it does | Privacy handling |
|------|-----------|--------------|------------------|
| `list_students` | optional `name` | Returns students the caller can act for, filtered by name if given. | Returns only `student_id`, `name`, `grade`, `coach_id`, `status`. |
| `get_roadmap` | `student_id` | Returns the roadmap (goals & milestones) for the student. | Checks caller role before data return. |
| `list_sessions` | `student_id`, optional `status` (`upcoming`/`past`) | Returns sessions for that student, filtered by status. "upcoming" means `start > now` and status `scheduled`; "past" means `start <= now` and not scheduled. | Same privacy checks. |
| `get_progress` | `student_id`, optional `from`/`to` dates | Returns progress entries within the inclusive date range. Dates in logs may be `DD/MM/YYYY`; they are normalised. | Privacy check. |
| `search_faqs` | `query` | Returns FAQ entries whose question or answer contains the query (case‑insensitive substring). | Open to all roles (FAQs are public). |
| `reschedule_session` | `session_id`, `new_datetime` | Moves a session to the new ISO‑8601 datetime. Persists the change to `sessions.json` and logs the action. | Only parent, coach, or the teen themselves may call. |
| `escalate_to_coach` | `student_id`, `reason`, `summary` | Creates a task for the student's coach. Returns a task object with a generated `task_id`. | Parent or coach may call. |
| `log_feedback` | `student_id`, `text` | Records feedback/complaint. Returns a `feedback_id`. | Teen (own), parent (linked), or coach (assigned). |

## Assumptions & Design Decisions
1. **"now"** is taken from `meta.json`; the service does **not** use the system clock.
2. Progress‑log dates are stored as strings; the `get_progress` tool normalises `DD/MM/YYYY` to `YYYY-MM-DD` before comparison.
3. The `reschedule_session` tool writes the updated `sessions.json` back to disk so that subsequent `list_sessions` calls see the new time.
4. Action logging (`actions_log.jsonl`) is append‑only; each line records the tool name, caller, args, and the result. This satisfies the requirement that changes be visible to later calls.
5. The `GET /tools` endpoint provides plain‑text descriptions and JSON schemas so a model can decide which tool to call and with which arguments.
6. If data is missing or the caller is not allowed, the tool returns an appropriate error **instead of guessing**. This fulfills the "no wrong answers presented as right" non‑negotiable.

## Testing
- The hidden test suite makes >50 automated checks against the service.
- Additional local tests can be written; see the `sample_calls.json` for expected request/response shapes.
- The `/reset` endpoint should be called between test runs to guarantee a clean state.

## Contact / Support
If anything is unclear, make a reasonable assumption, write it down in the README, and keep going. The evaluation cares about judgment more than volume.
