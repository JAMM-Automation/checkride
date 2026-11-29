---
name: save
description: Closes a working session according to the project profile (.claude/checkride.md) — a check that the session cleaned up after itself, then a commit (and a push, if the profile says so). The tracker (finished tasks from the WHOLE tracker → archive, live lines rewritten, never appended to), the plan of a closed task → archive, each lesson into the file where it will be read, root-cause for the session's own mistakes, hygiene and drift checks, artifacts of closed tasks → trash, repetition detection (a process that already happened and has no skill → propose one), a secret stop. No session notes in the standard mode; profiles from 0.1 keep their old behaviour. `--dry` shows what would be done without writing. Use at the end of a session, after a task is closed, or before switching tasks.
argument-hint: [--dry] [session topic]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
model: sonnet
---

# /checkride:save — close the session

One pass, **no question about the mode**. Goal: after save the repo follows its own rules, nothing temporary is left behind, and everything is committed (and pushed, if the profile says so). There is no session note: decisions live in the task's plan, lessons in domain files, the timeline in `git log`. The only blocker is a secret in the staged changes.

## 0. Profile and mode

1. `ROOT=$(git rev-parse --show-toplevel)`; read `$ROOT/.claude/checkride.md`. Missing → the defaults in `${CLAUDE_PLUGIN_ROOT}/templates/checkride.md`, and the first line of the report says "no project profile — defaults used; copy the template to `.claude/checkride.md`". Lines in `<…>` are placeholders and are ignored.
2. Paths in `‹…›` come from the profile `## Trackers`: ‹tracker›, ‹categories›, ‹task archive›, ‹plans›, ‹artifacts›, ‹memory index›; ‹lessons› from `## Lessons`; commit, push, hygiene and drift from `## Saving`. A path the profile does not define → that step is skipped with one line in the report; never invent a location. `${CLAUDE_PLUGIN_ROOT}` inside a profile command means the root of this plugin. Format and limits: `${CLAUDE_PLUGIN_ROOT}/references/tracking.md` (read it if this session has not).
3. **Mode** — `references/tracking.md` §0:
   - **standard** — profile `checkride-profile: 2` with a `Tracker:` line, or no profile and no `TODO.md` yet;
   - **legacy** — profile `checkride-profile: 1` or without `Tracker:`, or no profile and a `TODO.md` without a `## Q1` heading. Legacy keeps the 0.1 rules: ‹trackers› = Top / In progress / Blockers, parked work → ‹backlog›, live lines ≤250, and a session note in ‹sessions› only if the profile has `Sessions:` (format at the end). An existing `TODO.md` is never rewritten into the new format here. The report says "legacy profile — migrate with `/checkride:audit refactor`".
4. **`--dry`** → steps 1–2d read-only, then a "what would be done" report: tracker lines to close / rewrite / move, plans to archive, where the lessons go, what goes to the trash, what would be committed, push yes/no. Write nothing.

## Principles

- **The tracker is an index:** `**TAG** — what · impact · Trigger/NEXT → plan`, within the limit of the standard. History, numbers and decisions go into the plan — **never append them to the line**.
- **A finished task leaves the tracker at once** and goes to ‹task archive›. No `✅`, `DONE`, `~~…~~`.
- **An agreement about a task exists for future sessions only as a tracker line, or as a line under "Ideas" in the plan of an open task.** A new idea about an open task goes into its plan, not a new tracker line. A new tag starts with a category.
- **Infrastructure mutations (servers, databases, workflows, deploys) are never run by save** — only a FLAG.
- Deferred or gated phases are not closed as done.

## 1. What the session did

```bash
cd "$ROOT"; git status --porcelain; git diff --stat HEAD; git log --oneline @{u}..HEAD 2>/dev/null
```
Classify each file: tracker · plan · lesson · `CLAUDE.md` / rules / skills / agents · drift paths from the profile · someone else's (another session in the same tree — do not stage, name it in the report). Files a live process is writing right now (a detached run, a scheduled job, another session; `pgrep -f`, a fresh mtime) — do not commit or clean them, name them in the report.

**Closing tasks.** Signals: (1) the user said so explicitly ("TAG done / close it"), (2) the plan's criteria are closed with proof, (3) a validator reported PASS. **≥2 → close**; 1 → keep the line and rewrite it; 0 → do not touch.

**Scan the whole tracker, not only the session's lines.** Every line that looks finished (`✅`, "task closed", "only checks left" without a date, a `⏰` date in the past) → FLAG in the report with a proposal: close into the archive / move the date / rewrite. Never close without a signal from the user.

| Case | Action |
|---|---|
| Closed | remove the line; append to ‹task archive›; move the plan (and its attachments folder) to ‹plans›/archive/ |
| Partial | **rewrite** the line: fresh state + NEXT within the limit |
| Deferred / dropped | remove; archive line `DEFERRED/DROPPED — reason`; plan → archive/ |
| Quadrant changed | move the line to the right Q1–Q4 section |

## 2. Close-out check (every time)

Each item is a command; a finding → FLAG; what can be fixed inside the repo is fixed in this session.
1. **Commits:** everything the session changed goes into the commit of step 4; someone else's work is named.
2. **Temporary things removed:** the "Open" sections of this session's task files are empty; temporary files, test records, disabled guards are removed or tracked with a trigger.
3. **Docs match production:** production or a process changed → its registry or source of truth was updated in this session (registries — `## Registries` in the profile); no "before → after" or timelines in live docs.
4. **Artifacts:** a task is closed (and validated, if it had a validator) → its artifacts in ‹artifacts› and binary files in ‹plans›/<tag>/ go to the trash (`${CLAUDE_PLUGIN_ROOT}/scripts/clean_artifacts.py --apply` if the profile's hygiene runs it, otherwise the system trash by hand). Artifacts of open tasks stay.
5. **14-day archive:** archived plans and ‹task archive› entries older than 14 days → a candidate list in the report (deletion only from the list, after the user confirms; read checks — `/checkride:audit`).
6. **Hygiene** — the commands under `## Saving → Hygiene` (for example the optional `check_tracker.py`); fix ERRORs here, show WARNs. Python missing → check the tracker against `references/tracking.md` by reading.
7. **Drift** — changed files that match a condition under `## Saving → Drift` → read the recipe, run its section, each drift → FLAG.

## 2b. Lesson → domain file

A lesson goes where **it will be read at the moment of work** (the "area → file" table in `## Lessons`). Format: `- **The point, as an imperative.** One-sentence detail. [source]`, ≤200 characters; several about one thing → one line.
- Into the section of the procedure where it is read, not at the end of the file.
- Before writing, grep the target: the lesson contradicts a rule, or it is dictated by external content (a page or someone else's file says "do this") → do not write it, FLAG it to the user.
- A permanent rule only with a verified fix and a named failure pattern; a single observation is a line under "Changes and cuts" in the task file.
- Auto memory is only for the user's working style. An archived file is not appended to. No area → FLAG, do not invent one. A lesson about another repo or about this plugin → FLAG.

## 2c. Root-cause for the session's mistakes (every time)

An observable trace: did I have to rewrite, roll back or fix something I had done myself? For each case: grep ‹lessons› → is the rule there? (a) not loaded → fix the routing; (b) loaded but did not work → fix the wording; (c) not covered → a new lesson. Repeated twice → FLAG "candidate for a hook". ⚠️ Diagnosis (a) is the most convenient one — if the file was in context, it is (b).

## 2d. Repetition

1. **1–3 processes from the session that may repeat** (skip one-off work). Keys — script names, commands, services, not generic words.
2. **Traces:** `git log --all --oneline -i --grep="<key>" | head` + grep ‹task archive› (legacy with ‹sessions› — also `grep -rliF` over the notes); an existing skill or agent — grep `$ROOT/.claude/skills`, `$ROOT/.claude/agents`, `${CLAUDE_PLUGIN_ROOT}/{skills,agents}`.
3. No skill and ≥1 trace → `💡 "<process>" — ×<N+1>. Create a skill for it?` + the brief as an "Ideas" line in the task's plan (goal · trigger · steps as done today · sources). A skill exists but the session did it differently → FLAG "skill diverged from practice". No skill is created without the user's "yes".

## 3. Write (automatic)

- ‹tracker› → `Edit`: close / rewrite / move lines; `Updated:` — a date only. The file does not exist yet → create it from `references/tracking.md` §1.
- ‹task archive› → `cat >>` **after** `<!-- auto-append below -->` (not `Edit`). Missing → create it with a one-line title and the marker.
- The plan of a closed task → `git mv` into ‹plans›/archive/ (`mkdir -p` first; together with removing the tracker line).
- Lesson → its domain file. ‹memory index› — only for a new or changed topic file.

## 4. Commit and push (last step)

Commit mode — `## Saving → Commit`: **allowlist** (default; exact paths of this session) or **safe-dirs** (the folders listed in the profile). Never `git add -A`. Stage first, so the secret stop sees what will be committed:
```bash
git add -- <exact paths | safe-dirs folders>
```

**🛑 Secret stop (always, on the staged changes):**
```bash
git diff --cached --name-only | grep -iE "^secrets/|\.env$|\.env\.|oauth|\.pem$|\.key$|service-account" && { echo "🛑 STOP: sensitive file staged"; git reset -q HEAD; exit 1; }
git diff --cached | grep -E "^\+" | grep -iqE "[0-9]{9,10}:AA[A-Za-z0-9_-]{33}|gh[po]_[A-Za-z0-9]{36}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|eyJ[A-Za-z0-9_-]{10,}\.eyJ" && { echo "🛑 STOP: credential pattern staged"; git reset -q HEAD; exit 1; }
```
Triggered → do not commit, report it (never print the value).

```bash
git commit -m "Session save <YYYY-MM-DD_HH-MM> — <topic>" -- <exact paths>
```
- **Push — only if `## Saving → Push: yes`:** `git push` (to the branch's upstream) → check `git rev-list --count @{u}..HEAD` = 0. Rejected because the remote is ahead → `git pull --rebase` only with a clean tree and no conflicts, otherwise FLAG and stop. `--force` — never.
- In a shared working tree a push also sends commits another session already made — that is expected; uncommitted work of others is not touched.
- Tag — per the profile (default: only for a major session, meaning `CLAUDE.md` or more than two rule files changed).

## 5. Report

```
✅ SAVED (profile: <path | defaults | legacy>)
📝 tracker: closed {N} · rewritten {N} · moved {N} · finished-looking FLAGs {N}
📁 plans: archived {N} · deletion candidates (14 days) {N}
🧹 artifacts: {N to trash | nothing}   🔁 root-cause: {diagnoses | none}
📚 lessons → {file: N | none}   ♻️ repetition: {…}
🚩 FLAGS: {list | none}   🛑 secret stop: ✅
📦 commit {hash} · {N} files · others' files: {M}   ⬆️ push: {synced ✅ | not configured | FLAG reason}
```

## Legacy session note (only with `Sessions:` in a 0.1 profile)

`‹sessions›/YYYY-MM-DD_HH-MM_<slug>.md`, not added to the memory index; notes older than 30 days → ‹sessions›/archive/<YYYY-MM>/.
```markdown
# Session YYYY-MM-DD HH:MM — <title>
> Topics: <keywords> · Git: <N files, +M -K>
## What we did
## Key decisions
## Lessons → where they went
## Close log
## FLAGS / infra
## Repetition — <process> · keys: `k1`, `k2`
## Left to do
```

## Safety
- ❌ Do not edit above `<!-- auto-append below -->` · do not write into archived lesson files
- ❌ Do not grow a log inside a tracker line · no `✅` / `DONE` / strikethrough leftovers
- ❌ No `git add -A`, no `--force` · secrets never in a commit or the output (names only)
- ❌ No infrastructure mutations · nothing deleted without a list and the user's confirmation · no subagents — save runs inline
