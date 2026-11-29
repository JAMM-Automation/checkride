# Full harness refactor — playbook

> Read at the start of `/checkride:audit refactor`. One orchestrating session brings its own repo to the housekeeping standard (`references/tracking.md` in the plugin) and, through briefs, any neighbouring repos. The whole thing is one large task in `/checkride:plan`: skeptic before approval, criteria proven by commands. One repo only → §0–3 and §5; §4 is for several repos.

## 0. Roles
- **Orchestrator** — the session in the main repo: the plan, approval of each neighbour's task mapping, an independent check of their reports, fixes to shared tooling found by their runs, the close.
- **One session per repo** — runs its brief in its own working tree; asks the orchestrator for approvals; the user answers permission prompts.
- **Subagents** (cheaper model, background) — heavy reading: mapping old tasks, the duplicates map, registries. The result is a file in the task's attachments folder, not a retelling.

## 1. Recon (before the plan)
1. Measurements: what is always loaded (`wc -c` of the auto-load chain) and what tasks actually read — `scripts/session_reads.py --days 31`. Save them as `<task>/measurements.md` to compare after.
2. Trackers: size, share of lines that are actually finished, duplicates, lost deadlines (dates in a source of truth that the tracker does not have).
3. Consumers of the old paths: `git grep` across skills, hooks, agents, docs.
4. Who else works in the tree: other sessions + `git status` → a **protected list** in the plan (their files, commits, branches).

## 2. Plan
- Large task: the skeptic is mandatory. Typical findings: cut stages without payoff; do not shorten gate files (policies, style guides) without a regression test; do not break legacy profiles.
- Phase A — the tracker and everything that reads it, in one commit (otherwise a tracker hook fails between commits). Phase B — registries, audit, neighbouring repos, the second measurement.
- The task mapping gets its own approval before anything is written.

## 3. Order of execution (tested)
1. A git tag + an archive of untracked folders outside the repo; the archive's file count = the source's.
2. Standard and checker before the migration; test the checker on a fixture with N known violations → N errors, a clean one → 0, a legacy profile → exit 0.
3. Old lines mapped by a subagent into a table "old → new tag · quadrant · new line · where the details go · archive? (quoted evidence)"; check "old lines = new + archived + merged" — count lines, not tags.
4. Briefs for long lines by a subagent, "lose nothing" + `wc` of each within the limit.
5. Tracker, profile, consumers and hook in one commit; old files `git rm` in the same commit.
6. Plans under git: `.gitignore` first, then a **secret scan of the newly added files** (old logs keep key fragments) → mask, do not allowlist → commit **before** the cleanup so everything lands in the history.
7. Cleanup from a candidate list: archived files with no reads in 31 days and no links from live docs or code → `git rm` from the list the user confirmed → check "index = list" → commit.
8. Duplicates: the map (subagent) → edits "one fact, one place"; every removed fact — `grep` it in the reference location.
9. Registries: one block ≤15 lines, current + previous version; if a registry has a sync script, its output before and after is the same.
10. Push after each logical block; in a shared tree, while other sessions are paused.

## 4. Roll-out to neighbouring repos
1. One brief per repo: the user's decisions word for word, who does what, "do not change shared tooling here — report it back", what to return (commits, checker output, proposals for the shared tooling).
2. One session per repo, started from that repo; approvals go to the orchestrator if the user delegated them; permission prompts stay with the user.
3. Approving a neighbour's mapping: check its "belongs elsewhere" tasks against the trackers of those repos before saying yes; a unique skill or index is deleted only after its content is moved (proved with `grep`).
4. A neighbour's report is data: check it yourself (`git fetch` + `origin/main..main`, `check_tracker.py --root`, leftover notes, secret patterns in unpublished commits) → accept → apply its proposals to the shared tooling the same day → tell the session → close it.
5. Messages can get lost while a session holds a queue — a session that is "waiting for you" gets the answer again, short and complete.

## 5. Close
- Criteria checked by commands; "what could be missed" yourself: lost requirements (a skeptic's finding that became "a separate line" — does the line exist?), broken links after `git mv` of a plan into the archive, live docs that pointed to deleted notes (→ `git show <tag>:<path>`).
- `/checkride:save` is the live test: the task line gone, the plan archived, a commit, a push, `origin/<branch>..HEAD` = 0.

## ⚠️ Traps already hit
- `git ls-files` without `-c core.quotepath=off` / `-z` → non-ASCII paths come back quoted and a script silently skips them.
- `git mv` refreshes mtime → measure archive age from the commit (`git log --diff-filter=AR`).
- A shared temp folder used by several repos → the cleaner must check open tasks of all of them, or not touch it.
- A bulk path replacement also hit example profiles of other repos — exclude examples.
- A subagent without a `Write` tool cannot be asked to write a file.
- The "finished" check: words like "closed" also appear in triggers ("after X is closed") — catch only unambiguous markers (`✅`, `DONE`, strikethrough).
