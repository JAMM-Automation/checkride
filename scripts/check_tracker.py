#!/usr/bin/env python3
"""Task-tracker checker for the checkride housekeeping standard (`references/tracking.md`).

Checks the FORM, not the content: it never decides whether a task is done.
Paths and categories come from the project profile `.claude/checkride.md` -> `## Trackers`:
  - Tracker: `<path>`              (standard mode)
  - Categories: `A` · `B` · ...      (optional; no list -> category check skipped)
  - Plans: `<folder>`              (optional; plan sizes, binaries in git, archive age)
Legacy (profile `checkride-profile: 1`, or no `Tracker:` line, or no profile and a TODO.md
without a `## Q1` heading) -> exit 0 with a "legacy" note: the 0.1 format is not checked.
No profile and no TODO.md -> exit 0, nothing to check.

Usage:  python3 check_tracker.py [--root <repo>] [--tracker <file>] [--quiet]
Exit:   0 - clean or warnings only · 1 - errors
Python 3.8+, standard library only.
"""
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path

MAX_LINE = 200          # characters per task line
MAX_FILE = 10_000       # characters per tracker file
MAX_BRIEF = 40          # lines - brief (plan without a "## Stages" section)
MAX_TASKFILE = 120      # lines - task file
ARCHIVE_DAYS = 14       # archived plan older than this -> deletion candidate
DEADLINE_SOON = 7
SECTIONS = ("Q1", "Q2", "Q3", "Q4")
DEFAULTS = {"tracker": "TODO.md", "plans": ".claude/plans", "categories": []}
# unambiguous markers only: words like "closed" also appear in triggers ("after X is closed")
DONE_RE = re.compile(r"✅|☑|\bDONE\b|~~|\[x\]")
TAG_RE = re.compile(r"^- \*\*([A-Z][A-Z0-9-]+)\*\*")
# a link = a path in backticks (with a "/" or a file extension) or an http(s) URL; paths must exist
REF_RE = re.compile(r"`([^`\s]*/[^`\s]*|[^`\s]+\.[A-Za-z0-9]{1,6})`")
URL_RE = re.compile(r"https?://\S+")
STAGES_RE = re.compile(r"^## Stages\b")
TODAY = datetime.date.today()

findings = []


def add(level, where, n, msg):
    findings.append((level, where, n, msg))


def arg(name):
    i = sys.argv.index(name) + 1 if name in sys.argv else 0
    return sys.argv[i] if 0 < i < len(sys.argv) and not sys.argv[i].startswith("--") else None


def git(root, *a):
    return subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", *a],
                          capture_output=True, text=True).stdout


def git_root():
    r = arg("--root")
    if r:
        return Path(r).resolve()
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(out.stdout.strip() or ".").resolve()


def profile(root):
    """Returns (mode, settings). mode: 'standard' | 'legacy' | 'none'."""
    p = root / ".claude/checkride.md"
    if not p.exists():
        todo = root / DEFAULTS["tracker"]
        if not todo.exists():
            return "none", None
        if not re.search(r"^## Q1\b", todo.read_text(encoding="utf-8", errors="ignore"), re.M):
            return "legacy", None
        return "standard", dict(DEFAULTS)
    text = p.read_text(encoding="utf-8", errors="ignore")
    ver = re.search(r"^checkride-profile:\s*(\d+)", text, re.M)
    m = re.search(r"^## Trackers\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    sec = m.group(1) if m else ""

    def path_of(key):
        for mm in re.finditer(rf"^- {key}:\s*`([^`]+)`", sec, re.M):
            if "<" not in mm.group(1):
                return mm.group(1)
        return None

    tracker = path_of("Tracker")
    if (ver and ver.group(1) == "1") or not tracker:
        return "legacy", None
    cats = re.search(r"^- Categories:\s*(.+)$", sec, re.M)
    return "standard", {
        "tracker": tracker,
        "plans": path_of("Plans"),
        "categories": re.findall(r"`([A-Z][A-Z0-9]*)`", cats.group(1)) if cats and "<" not in cats.group(1) else [],
    }


def resolve(root, ref):
    ref = ref.split("#")[0].strip()
    if ref.startswith("~"):
        c = Path(ref).expanduser()
        return c if c.exists() else None
    for c in (root / ref, root / ".claude" / ref):
        if c.exists():
            return c
    return None


def check_deadlines(where, n, line):
    for raw in re.findall(r"⏰(\d{4}-\d{2}-\d{2})", line):
        try:
            d = datetime.date.fromisoformat(raw)
        except ValueError:
            add("ERROR", where, n, f"unreadable date ⏰{raw}")
            continue
        left = (d - TODAY).days
        if left < 0:
            add("ERROR", where, n, f"deadline ⏰{raw} passed {-left} days ago and the task is still open")
        elif left <= DEADLINE_SOON:
            add("WARN", where, n, f"deadline ⏰{raw} in {left} days")


def check_plan(root, where, n, tag, path):
    lines = path.read_text(encoding="utf-8", errors="ignore").split("\n")
    is_task = any(STAGES_RE.match(l) for l in lines)
    lim = MAX_TASKFILE if is_task else MAX_BRIEF
    if len(lines) > lim:
        kind = "task file" if is_task else "brief"
        add("WARN", where, n, f"{tag}: {kind} `{path.relative_to(root)}` has {len(lines)} lines (limit {lim}) "
                              f"- trim it next time you work on the task, bulky parts into attachments")


def check_tracker(root, prof, tracker):
    where = tracker.name
    text = tracker.read_text(encoding="utf-8")
    if len(text) > MAX_FILE:
        add("ERROR", where, 0, f"tracker is {len(text)} characters (limit {MAX_FILE}) "
                               f"- remove what is done, merge small items, drop dead ideas")
    cats, seen, section, found = set(prof["categories"]), {}, None, []
    plans_dir = (root / prof["plans"]).resolve() if prof["plans"] else None
    for n, line in enumerate(text.split("\n"), 1):
        s = line.rstrip()
        if s.startswith("## "):
            q = s[3:5]
            if q not in SECTIONS:
                add("ERROR", where, n, f"section «{s[3:]}» is not allowed - only Q1-Q4")
            section = q
            found.append(q)
            continue
        if not s.startswith("- "):
            continue
        m = TAG_RE.match(s)
        if not m:
            add("ERROR", where, n, f"line without a tag `- **TAG** — …`: {s[:60]}…")
            continue
        tag = m.group(1)
        if tag in seen:
            add("ERROR", where, n, f"{tag}: duplicate (line {seen[tag]})")
        seen[tag] = n
        if cats and tag.split("-")[0] not in cats:
            add("ERROR", where, n, f"{tag}: first word is not a category ({' · '.join(sorted(cats))})")
        if len(s) > MAX_LINE:
            add("ERROR", where, n, f"{tag}: line is {len(s)} characters (limit {MAX_LINE}) - details go into the plan")
        if DONE_RE.search(s):
            add("ERROR", where, n, f"{tag}: done marker in the tracker - finished tasks are removed and go to the task archive")
        has_trigger = re.search(r"Trigger\s*:", s, re.I) is not None
        if section == "Q1" and not re.search(r"NEXT\s*:", s):
            add("WARN", where, n, f"{tag}: Q1 without `NEXT:`")
        if section in ("Q2", "Q4") and not has_trigger:
            add("ERROR", where, n, f"{tag}: {section} without `Trigger:` - that is not deferred, that is forgotten")
        if section == "Q3" and not (has_trigger or "⏰" in s):
            add("ERROR", where, n, f"{tag}: Q3 without a ⏰ date or an event trigger - there is no open-ended monitoring")
        refs = REF_RE.findall(s)
        if not refs and not URL_RE.search(s):
            add("ERROR", where, n, f"{tag}: no link to a plan or source of truth")
        for r in refs:
            if r.startswith(("http://", "https://")):
                continue
            p = resolve(root, r)
            if p is None:
                add("ERROR", where, n, f"{tag}: link `{r}` leads nowhere")
            elif plans_dir and str(p.resolve()).startswith(str(plans_dir)) and p.suffix == ".md":
                check_plan(root, where, n, tag, p)
        check_deadlines(where, n, s)
    for q in SECTIONS:
        if q not in found:
            add("ERROR", where, 0, f"section {q} is missing")


def check_plans_dir(root, prof):
    if not prof["plans"] or not (root / prof["plans"]).is_dir():
        return
    plans = root / prof["plans"]
    for f in git(root, "ls-files", prof["plans"]).split("\n"):
        if f and not f.endswith(".md") and not os.path.basename(f).startswith("."):
            add("ERROR", prof["plans"], 0, f"binary / non-md file in git: {f} - artifacts belong outside the repo")
    arch = plans / "archive"
    if not arch.exists():
        return
    blob = []  # live docs and code: an archived plan that something links to is not a deletion candidate
    for f in git(root, "ls-files").split("\n"):
        if f.endswith((".md", ".py", ".ts", ".js", ".mjs", ".json", ".sh", ".yaml", ".yml", ".toml")) and "/archive/" not in f:
            try:
                blob.append((root / f).read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                pass
    blob = "\n".join(blob)
    # age from the commit that moved the file into the archive (git mv/add), not mtime: mv refreshes mtime
    added, ts = {}, None
    for line in git(root, "log", "--diff-filter=AR", "--name-only", "--format=@%ct", "--",
                    str(arch.relative_to(root))).split("\n"):
        if line.startswith("@"):
            ts = int(line[1:])
        elif line and ts and line not in added:
            added[line] = ts

    def age(p):
        t = added.get(str(p.relative_to(root)))
        return (TODAY - datetime.date.fromtimestamp(t if t else p.stat().st_mtime)).days

    old = [p for p in arch.rglob("*.md") if p.exists() and age(p) > ARCHIVE_DAYS and p.name not in blob]
    if old:
        add("WARN", prof["plans"] + "/archive", 0,
            f"{len(old)} archived plans older than {ARCHIVE_DAYS} days with no links from live docs or code "
            f"- deletion candidates (check reads with /checkride:audit)")


def main():
    quiet = "--quiet" in sys.argv
    root = git_root()
    mode, prof = profile(root)
    if mode == "none":
        if not quiet:
            print("ℹ️ no profile and no TODO.md - nothing to check")
        return 0
    if mode == "legacy" and not arg("--tracker"):
        if not quiet:
            print("ℹ️ legacy tracker format (checkride 0.1) - not checked; migrate with /checkride:audit refactor")
        return 0
    prof = prof or dict(DEFAULTS)
    t = arg("--tracker") or prof["tracker"]
    tracker = Path(t) if Path(t).is_absolute() else root / t
    if not tracker.exists():
        print(f"🛑 tracker {t} does not exist")
        return 1
    check_tracker(root, prof, tracker)
    if not arg("--tracker"):
        check_plans_dir(root, prof)

    if not findings:
        if not quiet:
            print(f"✅ {tracker.name} - clean")
        return 0
    errs = [x for x in findings if x[0] == "ERROR"]
    for level in ("ERROR", "WARN"):
        rows = [x for x in findings if x[0] == level]
        if not rows:
            continue
        print(f"\n{'🔴' if level == 'ERROR' else '🟡'} {level} ({len(rows)})")
        for _, w, n, msg in rows:
            print(f"   {w}:{n or '-'}  {msg}")
    print(f"\nTotal: {len(errs)} error · {len(findings) - len(errs)} warn")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
