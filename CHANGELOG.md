# Changelog

## 0.2.0 — 2026-11-30

Housekeeping: the project's own memory stays small enough to be read every session.

- **Housekeeping standard** `references/tracking.md`: one tracker file in four quadrants (Q1–Q4), category-first task tags, lines ≤200 characters, a plan that grows from a brief into the task file, plans in git, a 14-day archive, artifacts outside the repo, registries as current state.
- **`save` rewritten** as a close-out check: no session notes; finished tasks from the whole tracker go to the archive; the closed task's plan is archived; temporary files, docs-vs-production and artifacts are checked; repetition is detected from `git log` and the task archive; push only if the profile says so.
- **New skill `audit`**: what every session loads, what tasks actually read, duplicated facts, registries, the tracker; mode `refactor` with a full playbook.
- **Optional scripts** (Python 3.8+, standard library only): `check_tracker.py`, `clean_artifacts.py` (system trash, refuses unsafe zones, never touches files tracked in git), `session_reads.py` (best effort, reads local transcripts).
- `grill`: after a pause, checks `git log` of the task's area before asking again; questions settled by other work are dropped.
- `plan`: an existing brief is grown into the task file; follow-ups go to the tracker; closed task files are archived by `save`.
- `architect`: stage 0 is a git tag plus a copy of anything untracked. Executors: a brief that asks for an action needs an agent with the tool for it.
- `save` stages the exact paths before the secret stop and commits only them; push goes to the branch's upstream.
- Profile template: `checkride-profile: 2`, keys `Tracker:`, `Categories:`, `Plans:`, `Task archive:`, `Artifacts:`; the unused `Task tag regex:` key is gone; `Push: no` stays the default.
- `templates/CLAUDE.md` points to the housekeeping standard; `.gitignore` covers Python caches.

### Upgrading from 0.1.x

Nothing breaks on update. A profile with `checkride-profile: 1` (or without a `Tracker:` line), and a repo without a profile whose `TODO.md` has no `## Q1` heading, run in **legacy mode**: Top / In progress / Blockers and a backlog as before, session notes only if the profile has `Sessions:`, and an existing `TODO.md` is never rewritten. `check_tracker.py` skips legacy trackers. To move to the new format, run `/checkride:audit refactor` and plan the migration with `/checkride:plan`.

## 0.1.1 — 2026-11-24

- The architect agent gets the absolute paths of the plan references from the caller.
- `save` creates missing tracker and archive files (with the append marker) and archive folders.
- Placeholders in `<angle brackets>` in the profile template are ignored when no profile exists.
- `grill` blocks subagent fan-out under both tool names (`Task`, `Agent`).
- `creative-director` made surface-neutral: no chat-bot or single-button assumptions; marked optional.
- Examples in the agents made domain-neutral; Unix assumption noted for long runs.

## 0.1.0 — 2026-11-24

First public release.

- Skills: `plan`, `grill`, `save`.
- Agents: `architect`, `skeptic`, `validator`, `creative-director`.
- Templates: project profile (`templates/checkride.md`) with working defaults, `CLAUDE.md` rules.
- Example: a full walkthrough of one task from plan to close.
