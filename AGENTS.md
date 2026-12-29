# AGENTS.md: guide for AI agents in Sweetspot

This is the only guide. If `CLAUDE.md` or `GEMINI.md` exist, they only point here.

## Mission

Desktop application (Windows and Linux) for organizing and analyzing cycling activities. Free (GPL-3.0), local-first, offline-first, one athlete per installation.

Scope is in `docs/SCOPE.md`. On 2026-12-26 the author included heart rate zones and recalculation of already imported activities in the MVP. Training plans remain out of scope (power zones and FTP came in on 2026-12-27, see below).

On 2026-12-27 the author approved an optional online map under the route. It is the only network use
in the app. The same day, the picture map was replaced by vector data from OpenFreeMap, drawn by
the app in its own colors.

Also on 2026-12-27, with the MVP done and the app in the polishing phase, the author brought the
route heat map into scope. It works offline and never requests map tiles. The daily consistency grid was added the same day.

Also on 2026-12-27 the author adopted a new interface mockup: favorite rides, a dashboard with a
week, month or year switch (which replaces the separate year screen), trend lines, comparison with
the previous period and volume bars. A global search was left out for now.

Also on 2026-12-27 the author brought FTP and power zones into scope, with a profile screen (weight,
height, FTP, zones and the dashboard metrics to show).

On 2026-12-28 the author brought equipment into scope: bikes with their specs and a maintenance
list due by distance or days.

Also on 2026-12-28 the author brought power estimation into scope. An estimate is always labeled as
one, and measured power wins over it.

Also on 2026-12-28 the author brought an advanced mode into scope: normalized power, intensity,
training load and best efforts. Training planning is still out.

Also on 2026-12-28 the author brought workouts into scope (ready-made and personal ones, exported
to a file) and the written contracts for future integrations. Scheduled training plans, logins and
any network integration are still out.

On 2026-12-29 the author brought into scope pictures on activities, a training notebook kept inside
each ride (feeling, effort and text) and a fuller first screen.

Later on 2026-12-29 the author brought into scope an optional AI chat (Google Gemini) with the
user's own API key. It is the second and last network use in the app, under the rules below.

## When a request conflicts with this guide

Before acting, confirm two things with the user:

1. Whether the rule really should be broken.
2. Whether this `AGENTS.md` should be changed to match the new request.

## Before editing

1. Read `README.md`, `ARCHITECTURE.md`, this file, `docs/SCOPE.md`, and `docs/CONTRACTS.md`.
2. Inspect the existing code.
3. Identify the responsible module and make small, surgical changes.

If the task could affect user data, architecture, contracts, or scope, stop and ask.

## Architecture boundaries (`src/sweetspot/`)

| Layer | Responsibility |
|---|---|
| `core/` | Models, domain rules, and metrics. No Qt, no SQL, no file reading. |
| `database/` | SQLite, explicit SQL, transactions, and migrations. |
| `importers/` | Reading, validating, and normalizing GPX and FIT. |
| `platform/` | Paths, atomic writes, backups, and OS differences. |
| `services/` | Use cases; coordinate the layers above. |
| `ui/` | Presentation. Accesses data only through `services/`. |
| `i18n/` | Translations. |
| `integrations/` | Approved network services (today, only Gemini). |

A test (`tests/unit/test_architecture.py`) verifies allowed imports and that only `ui/` imports Qt.

## Code

- Python 3.11+, with type hints on all signatures (`mypy src`).
- Ruff (`ruff check`, `ruff format`), lines up to 100 characters.
- `PascalCase` for classes, `snake_case` for functions and modules, `UPPER_CASE` for constants.
- Every `.py` file starts with `# SPDX-License-Identifier: GPL-3.0-only`.
- Comments and docstrings in **plain English**. Docstring required on every module, class, and function with 20 lines or more.
- Comments explain why, not what the code repeats.
- No `print` (use logging) and no `except: pass`.

## How we work

Direction is decided together. The agent implements and explains everything written: what it does, why, and how to test.

## Languages

- Conversation with the user: Brazilian Portuguese.
- Interface: Portuguese (`pt-BR`) and English (`en`) from the start, plus Spanish (`es`), added by the
  author on 2026-12-27. No hardcoded visible text in code: use `tr("key")`. A test fails if a key is missing in any language.

## Data

- The imported file (GPX or FIT) is the original source and is never modified.
- Before changing the database schema, the app saves a backup. Recalculation only fills derived values and never alters what the user edited.
- Attached pictures: the app keeps only a reduced copy without metadata (no GPS) and never changes the
  user's file. The copy goes into backups and follows a change of activity folder.
- XML with `DOCTYPE` is rejected before parsing.
- Atomic writes for every file written by the app.
- An import never leaves a half-written activity.
- Tests use `tmp_path`, never the user's real folder.
- Real activities (GPX, FIT) may contain home location: do not add them to the repository without explicit permission.

## Forbidden without approval

- Adding dependencies.
- Using an ORM, Qt WebEngine, or telemetry.
- Any network use other than the optional map and the optional AI chat described in `docs/SCOPE.md`.
  The map stays off by
  default, only loads what is on screen (no prefetching or area downloads), honours the provider's
  cache and attribution rules, and tests never reach the real server.
- The AI chat stays off until the user saves their own key, sends only the fields the user ticked,
  never GPS positions, pictures or file names, and asks before sending each new set of data. The key
  stays in its own file, outside `settings.json`, backups and logs.
- Implementing or leaving stubs for anything outside `docs/SCOPE.md`.
- Changing `docs/CONTRACTS.md` silently.

## Tests

- `tests/unit/`: logic, no widgets.
- `tests/ui/`: anything that creates a `QApplication` or widget.
- `tests/integration/`: multiple layers with real files.

File names describe the protected behavior (`test_import_rejects_running.py`).

## Commits

In English, imperative mood, one change per commit. Never rewrite published history.

## When finishing a task

Run `ruff check`, `ruff format --check`, `mypy src`, and `pytest`. Review the diff, update `CHANGELOG.md` if the user will notice the change, and respond in Portuguese with:

1. Summary.
2. Files created or modified.
3. Key technical decisions.
4. Tests and commands run.
5. Actual results.
6. Remaining issues and risks.
7. Recommended next step.

Never claim a test passed without running it.