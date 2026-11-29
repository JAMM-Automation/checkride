---
name: audit
description: Audits the agent harness of the current repo (`CLAUDE.md`, `.claude/`) against the project profile (.claude/checkride.md) — what is loaded into every session, which files tasks actually read (frequency and cost from Claude Code transcripts, optional script), facts kept in more than one place, stack registries, tracker and archive against the checkride housekeeping standard, agents and skills. Mode `refactor` — the playbook for moving a repo (or several) to the standard in one planned task. Read-only: returns a report and a candidate list; changes go through /checkride:plan. Run every month or two, after a model release, or when sessions start to feel slow or forgetful.
argument-hint: [refactor] [--days 31]
allowed-tools: Read, Glob, Grep, Bash, Task, Agent
---

# /checkride:audit — harness audit

Read-only. Goal: find what costs tokens without paying back, and what breaks the housekeeping standard (`${CLAUDE_PLUGIN_ROOT}/references/tracking.md`). Profile: `ROOT=$(git rev-parse --show-toplevel)`; read `$ROOT/.claude/checkride.md` (`## Trackers`, `## Lessons`, `## Registries`, `## Saving`); no profile → the template defaults, said in the first line.

The scripts below are optional (Python 3.8+, standard library). Without Python, do the same checks by reading and `grep`, and say so in the report.

## 1. What every session loads
- `wc -c -l` for the user-level `CLAUDE.md`, the project `CLAUDE.md`, every rule file loaded without a path scope, the memory index and everything they import with `@`. Bytes / 4 ≈ tokens (more for non-Latin text).
- Compare with the current Claude Code documentation on memory and rules (sizes it recommends, how much of the memory index is loaded). A file imported with `@` that is also auto-loaded is loaded twice.
- In a terminal session, `/context` shows what the current session actually holds — compare it with the list above.

## 2. What tasks actually read
```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/session_reads.py --days 31 --top 25   # --days from the arguments, if given
```
Best effort (the transcript format is not a public API). The top files by tokens and by number of sessions are the main candidates: split into a core plus sections read on demand, move history out, remove duplicates. **A gate file** (a policy or style guide that a reviewer agent reads in full) is shortened only with a regression test: a set of texts with known violations, verdicts before = after.

## 3. One fact, one place
A read-only subagent (cheaper model) with a mandate: follow the auto-load chain → facts that live in ≥2 places (infrastructure, guards, secrets rules, destructive-action rules, lists of agents and skills, "area → file" maps) → a table "fact · where (file:line) · reference location · what to do with the rest". Reference locations: a rule — one `CLAUDE.md`; the state of a component — its registry (`## Registries`); the "area → file" map — `## Lessons` of the profile; auto memory — only the user's working style.

## 4. Stack registries
Every component (services, sites, databases, servers, workflows, bots, domains, secrets, agents and skills) has exactly one registry listed in `## Registries`; one block ≤15 lines; current + previous version with a rollback; no logs. A component without a registry, or its data duplicated elsewhere → the report.

## 5. Tracker, plans, archive, artifacts
- `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_tracker.py` — 0 ERROR; WARNs into the report.
- Archived plans and task-archive entries older than 14 days: `session_reads.py --unread <plans archive folder>` + `git grep` for links from live docs → a list "delete / rewrite the links first".
- `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/clean_artifacts.py` (dry run) — what sits in the artifact folders and in folders of closed tasks.
- Legacy profile (checkride 0.1: `Priorities:` + `Backlog:` + `Sessions:`) → recommend the `refactor` mode.

## 6. Agents, skills, models
- Every agent: `model` set explicitly; a workflow step that needs a tool missing from `tools:` is dead from the day it was written.
- Skills: valid frontmatter, a short description, `SKILL.md` under ~500 lines, details in `references/`.
- After a model release: rules older than ~3 months — "does the model do this on its own now?" → remove or move to on-demand.
- Built-in diagnostics (`/doctor`, `/context` in a terminal session) — compare with reality; they can count something live as dead.

## 7. Mode `refactor` — moving a repo to the standard
**Full playbook — `references/refactor-playbook.md`** (roles, recon, order, roll-out to other repos with one session each, close, traps). Short order, each item a stage of `/checkride:plan`:
1. Backup: a git tag + an archive of untracked folders (plans, notes) outside the repo.
2. Profile `## Trackers` in the new format: `checkride-profile: 2`, `Tracker:`, `Categories:`, `Plans:`, `Artifacts:`.
3. One tracker Q1–Q4 with category-first tags; the old lines mapped in a table "old → new · quadrant · where the details go", the user's approval, a count check "old lines = new + archived + merged".
4. Briefs for long lines in ‹plans›; plans under git (`.md` only), a secret scan before the commit (mask, do not allowlist).
5. Consumers of the old paths: `git grep` → 0 in live files; a hook or the save hygiene on `check_tracker.py`.
6. Session notes removed (history is git); agents that read them repointed to plans and sources of truth.
7. Cleanup: archives with no reads (§2 `--unread`) and no links → `git rm` from a list the user confirms; task archive 14 days.
8. Duplicates (§3) and registries (§4) — edits from the table.
9. `/checkride:save` with push (if the profile allows) → `git rev-list --count origin/<branch>..HEAD` = 0.

## 8. Report
```
📊 AUDIT <repo> (<date>)
Always loaded: {N} KB ≈ {T}k tokens (files: …)
Top reads ({days} days): {file — sessions, ≈tokens} ×5
Duplicates: {N} (top 5 with the reference location)   Registries: gaps {…} · duplicates {…}
Tracker: {0 ERROR | …}   Archive >14 days: {N} (no links {M})   Artifacts: {N}
Agents/skills: {issues}
Recommendations (by value): 1. … 2. …
```
Anything critical → propose `/checkride:plan`.
