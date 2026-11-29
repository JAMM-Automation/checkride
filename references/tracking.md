# Housekeeping standard — tracker, plans, archive, artifacts, registries

> Shared by `/checkride:save`, `/checkride:plan`, `/checkride:grill` and `/checkride:audit`. Paths and the list of categories live in the project profile (`.claude/checkride.md` → `## Trackers`); this file holds the format and the limits. The optional `scripts/check_tracker.py` checks the form rules of §1, the category of §2, plan sizes of §3, binaries of §4 and archive age of §5; the rest is checked by `/checkride:save` and `/checkride:audit` by reading.

## 0. Which mode applies

| Situation | Mode |
|---|---|
| Profile with `checkride-profile: 2` and a `Tracker:` line | **standard** (this file) |
| Profile with `checkride-profile: 1`, or without a `Tracker:` line | **legacy** — the 0.1 rules: `TODO.md` with Top / In progress / Blockers, a separate backlog, session notes if the profile has `Sessions:` |
| No profile, `TODO.md` does not exist yet | **standard**, with the defaults below |
| No profile, `TODO.md` exists without a `## Q1` heading | **legacy** — an existing file is never rewritten into the new format without the user |

Moving from legacy to standard is a task of its own: `/checkride:audit refactor`.

## 1. Task tracker — one file

One file per repo (‹tracker›, default `TODO.md`), small enough to be read in every session. No separate "priorities", "backlog" or "debt" files.

```markdown
# Tasks — <repo>
> Format and limits: checkride `references/tracking.md`. Category = first word of the tag: <list from the profile>. Line ≤200: `**TAG** — what · impact · Trigger: … → plan`. Done tasks go to the task archive and are not marked here. Updated: YYYY-MM-DD

## Q1 · Urgent and important
## Q2 · Important, not urgent
## Q3 · Urgent, not important
## Q4 · Ideas
```

| Section | What goes there | Required in the line |
|---|---|---|
| Q1 | hits production, users, reputation or money and has to be done soon | `NEXT:` |
| Q2 | leads somewhere valuable later; planned ideas; deferrals without critical consequences | `Trigger:` |
| Q3 | due on a date: scheduled runs, one-off checks, time-boxed work with no production or money impact | `⏰YYYY-MM-DD` or an event trigger |
| Q4 | neither: ideas for later | `Trigger:` |

- **There is no open-ended monitoring.** If it works, the task is done and goes to the archive; whatever needs one more look is a Q3 line with a date.
- **A line is ≤200 characters:** `**TAG** — what · what it affects · Trigger: … → <path to the plan or source of truth>`. Phase history, numbers and decisions never go into the line — they go into the plan.
- **The file is ≤10,000 characters.** Overflow means: remove what is done, merge small items into one plan, drop dead ideas — not raise the limit.
- **A finished task is removed from the tracker at once** and goes to ‹task archive›. `✅`, `DONE`, `~~…~~`, "done", "closed" inside the tracker are errors.
- One tag, one line. A task that belongs to another repo is not kept here, not even as a pointer.
- The `Updated:` header holds a date only.

## 2. Naming — a hard rule

**The first word of a tag is a category** from the closed list in the profile (`## Trackers → Categories`). Then 1–3 meaningful words, Latin letters, hyphens: `API-RATE-LIMIT`, `SEC-KEY-ROTATION`.
- A task that serves one product area → that area's category, even when the work is infrastructure. Several areas → the one whose users or money it touches; a tie → a cross-cutting category.
- Cross-cutting categories are for what belongs to no area (for example `INFRA`, `SEC`, `DOCS`, `RESEARCH`).
- Plan file = the tag in lower case: `API-RATE-LIMIT` → `‹plans›/api-rate-limit.md`. Attachments go into a folder with the same name.
- "What is open in area X" = `grep '\*\*X-' ‹tracker›` + `ls ‹plans›/x-*`.
- No categories in the profile → the category check is skipped.

## 3. A plan is a brief that grows

One file per task in ‹plans›, from idea to close. There is no separate "brief" and "plan".

- **Brief** (task not started) — ≤40 lines:
  ```markdown
  # TAG — title
  > Category · Q<n> · Created: YYYY-MM-DD
  ## What          ← what to do, 1–3 lines
  ## Impact        ← what it affects (users, money, production, an area)
  ## State and NEXT ← what is known, where to start
  ## Ideas         ← what came up between sessions and is closed by this task (line · date)
  ## Links         ← source of truth, commits, related plans
  ```
- **Task file** (after `/checkride:plan`) — template `skills/plan/references/task-template.md`, ≤120 lines; bulky material goes into attachments.
- A brief is created only when the content does not fit into the tracker line and there is no source of truth to point to.
- An idea that comes up in a session and belongs to an open task goes into the "Ideas" section of its plan, not into a new tracker line.

## 4. Plans in git

- ‹plans›/`*.md` are committed; binary files (screenshots, mockups, HTML, PNG, PDF, video) are not — they go to ‹artifacts›.
- Keys and tokens — never (the secret stop in `/checkride:save`). Personal data — only what the task cannot be done without.

## 5. Life cycle: 14-day archive → deletion

1. Task closed → tracker line removed, entry appended to ‹task archive›, plan moved to ‹plans›/archive/.
2. After **14 days** an archived plan is deleted (`git rm`; the history stays in git) if nobody read it in that time (`/checkride:audit`), nothing live links to it, and it is not needed for a rollback.
3. ‹task archive› keeps **14 days**; older entries are deleted (git keeps them).
4. Before deleting a file that is not in git yet (for example plans from before this standard), commit it so it stays in the history.
5. No session notes: decisions live in the plan, lessons in domain files, the timeline in `git log`.
6. Deletion only from a list, after the user confirms it.

## 6. Session artifacts live outside the repo

Everything a session creates for viewing (mockups, visualisations, diagrams, browser screenshots) is written to ‹artifacts› (default: the session's scratch directory, or a folder outside the repo named in the profile), not into the repo. After a task is closed (and validated, if it had a validator), `/checkride:save` moves that task's artifacts to the system trash. Artifacts of open tasks stay.

## 7. Registries

A registry is the current state, not a log.
- One block per component, ≤15 lines: identifier, addresses, triggers, bindings (secret names only), code location, deploy, rollback, **current + previous version** with the rollback command. Purpose and details go into the component's README, by link.
- No deploy or change logs: history is `git log` and the platform's own output.
- A mismatch between a registry and production is fixed in the same session.

## 8. Checker (optional)

`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_tracker.py [--root <repo>] [--quiet]` — Python 3.8+, standard library only. Reads the profile and checks §1–§5. Exit code 0 — clean or warnings only, 1 — errors. Fix errors in the same session. Run it from `## Saving → Hygiene` in the profile, or from a hook after edits to the tracker. Without Python the rules above still apply; the skills check them by reading.
