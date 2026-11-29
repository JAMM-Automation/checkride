---
checkride-profile: 2
---
# checkride project profile

> Copy this file to `.claude/checkride.md` in your repo and edit it. Every section is optional: a missing section means "not used in this project" and the step that reads it is skipped with one line in the report.
> When no profile exists at all, the skills use the defaults written below as-is. Lines in `<angle brackets>` are placeholders: they are ignored until you replace them with real values.
> Skills and agents never contain repo paths of their own — everything project-specific lives here.

## Project
- Name: <repo name> · main branch: `main`
- Report language: the language the user writes in
- Secrets: <where they live and how to read them, e.g. "environment variables only, never print values">

## Guards
> Work that does NOT belong in this repo. Format: signs of the task → the redirect sentence. The skills stop after the sentence.
- <e.g. "Mobile app, iOS, Android → «This belongs to the mobile repo — open a session there.»">

## Trackers
> Format and limits: `references/tracking.md` in the plugin. A profile without the `Tracker:` line (or with `checkride-profile: 1`) runs in legacy mode — the 0.1 rules.
- Tracker: `TODO.md` (one file, sections Q1–Q4)
- Categories: `PRODUCT` · `INFRA` · `SEC` · `DOCS` · `RESEARCH` (first word of every task tag; replace with your own areas)
- Task archive: `.claude/archive-tasks.md` (append after `<!-- auto-append below -->`; keeps 14 days)
- Plans: `.claude/plans` (only `.md` in git; file = tag in lower case; closed → `.claude/plans/archive/`, 14 days)
- Artifacts: <a dedicated folder outside the repo for viewable session output, e.g. `~/tmp/<repo>/`> (not set → the session's scratch directory)
- Memory index: none

## Lessons
> Where a lesson goes, so it is read at the moment of work. Area → file → when it gets loaded.

| Area | File | Loaded |
|---|---|---|
| everything else (fallback) | `.claude/lessons.md` | read by `/checkride:plan` during recon |
| <e.g. database> | <`docs/db.md`> | <when the task touches the database> |

## Registries
> Where to check what already exists before proposing a new tool (the skeptic's reuse lens, the plan's recon).
- `.claude/skills/`, `.claude/agents/`, `scripts/`
- <e.g. `docs/services.md` — every deployed service and its owner>

## Executors
> Optional: extra skill/agent folders, forbidden modes, fan-out limits, long-run specifics.
- Parallel subagents: at most 5 without asking
- <e.g. "a worktree session never deploys">

## Production
> What "production" means here and how to read it without changing it. The validator reads only this section for access.
- <e.g. "API: https://api.example.com — read with `curl -s`; database: read-only role via `psql \"$DATABASE_URL_RO\"`">
- Forbidden for the validator: <anything beyond the default read-only rules>

## Saving
- Commit: allowlist (only files the session touched for its topic; or `safe-dirs: <folders>`)
- Push: no
- Tag: only for major sessions
- Hygiene: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_tracker.py` (optional, needs Python 3; delete the line if you do not use it)
- Hygiene: <other commands to run on every save, e.g. `npm run lint --silent`>
- Drift: <condition → recipe file, e.g. "migrations/ changed → read docs/db.md §Drift">

## Grilling
> Domain branches `/checkride:grill` must cover in addition to the shared ones.
- <e.g. "Pricing: does the change touch existing customers?">
- After the interrogation: <where to hand repo-specific work, e.g. "copy → the creative-director agent">

## Copy
> Read by the creative-director agent before editing any public text.
- Style guide: <path or "none">
- Forbidden phrases: <path or list>
- Legal rules for public text: <path or "none">
