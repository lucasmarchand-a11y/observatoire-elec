# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Serverless public dashboard of French day-ahead electricity prices and production mix, updated daily by GitHub Actions and served by GitHub Pages from `docs/`. It is also a GitHub training project: comments mentioning "exo N" refer to training exercises.

## Language

- Always answer the user in French.
- Existing code is in French (identifiers, comments, commit messages). Do not translate it unless asked.
- New code is in English: identifiers, comments, docstrings, commit messages and PR titles.
- Keep comments simple and beginner-friendly.

## Commands

```bash
python -m venv .venv && .venv\Scripts\activate    # Windows
python -m pip install -r requirements.txt         # use "python -m pip": pip.exe is blocked on this PC
pytest -v                                         # all tests (no network)
pytest tests/test_collect.py::test_eco2mix_valeur_lue   # a single test
python scripts/collect_eco2mix.py                 # no API key needed
python scripts/collect_prix.py                    # needs ENTSOE_TOKEN in .env
```

No build step, no linter configured. To view the site locally, serve `docs/` (e.g. VS Code Live Server on `docs/index.html`); opening the HTML via `file://` breaks the CSV `fetch`.

Note: the ENTSO-E API may be unreachable from the local corporate network (HTTP 599). If so, test `collect_prix.py` through the GitHub Actions workflow (Run workflow) instead.

## Architecture

**Collect -> commit CSV -> static site.**

1. `.github/workflows/collect.yml` runs daily at 13:00 UTC: runs both collectors, then commits `docs/data/` as `github-actions[bot]` with message `data: mise à jour YYYY-MM-DD`, pushing straight to `main` via the `DATA_PUSH_TOKEN` PAT (bypasses the `main` ruleset). Expect these bot commits on `main`; don't hand-edit `docs/data/*.csv`.
2. `docs/` is the GitHub Pages root. `dashboard.js` fetches the CSVs with **relative paths** (required on Pages, the site is served under `/observatoire-elec/`), parses them with a naive `split(",")` (so CSV values must never contain commas or quotes), and draws charts with Chart.js 4.6.3 loaded from a CDN (pinned version). `index.html` is a self-contained cost simulator with inline JS.
3. `.github/workflows/ci.yml` runs `pytest -v` on every PR. The job name `tests` is the required check in the `protect-main` ruleset: don't rename it. Changes to `main` go through PRs.

### Collector pattern (`scripts/`)

Each collector splits into:
- `telecharger(...)`: the network call (ODRÉ éCO2mix API, or ENTSO-E via `entsoe-py`);
- `vers_tableau(...)`: a pure transform to a DataFrame, which is what tests cover (with `tests/fixtures/` or hand-built series, never the network);
- `main()`: `lire_csv` -> `fusionner` -> `ecrire_csv` from `csv_utils.py`.

Keep this split for any new collector: network on one side, pure transform on the other, so it can be tested.

Data invariants, relied on by both the site and `tests/test_data.py` (which validates the **committed** CSVs, so bad data fails CI):
- Key column `horodatage_utc`, ISO UTC with `Z` suffix (`2026-12-15T13:00:00Z`). The site converts to Europe/Paris for display. `prix.csv` also has `horodatage_paris` (ISO with offset, `2026-12-15T14:00:00+01:00`), derived from the key by `add_paris_time` and recomputed for every row on each run.
- `fusionner` dedupes on the timestamp keeping the newest row, then sorts: collectors are idempotent and re-runs are safe.
- Day-ahead prices are at 15-min resolution since October 2025 (96/day); older data was hourly. Code must accept both.

`pytest.ini` puts `scripts/` on `pythonpath`, so tests and scripts import modules by bare name (`from csv_utils import ...`). Scripts must be run as `python scripts/<name>.py`, not as packages.

## Secrets

`ENTSOE_TOKEN` comes from `.env` locally (loaded by `python-dotenv`) and from a GitHub Secret in Actions. `.env.example` is the committed template (no value). `.env` is in the Claude deny list in `.claude/settings.json`: don't try to read it, and never print a token.

## Rules

- Work on a `feat/...`, `fix/...`, `docs/...` or `chore/...` branch, never on `main`.
- Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`).
- Every new function in `scripts/` gets a test in `tests/`, with a fixture, no network.
- Ask before adding a dependency, then pin its exact version in `requirements.txt`.
- Public repo: no internal or personal data.
- Never push without asking.

## Before saying "done"

- `pytest -v` passes.
- The site loads with no error in the browser console.
- Summarize the changed files and what the user should check by hand.
