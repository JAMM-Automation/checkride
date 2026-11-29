#!/usr/bin/env python3
"""Moves session artifacts to the system trash (recoverable). checkride housekeeping standard §6.

What it touches (a file tracked in git - never):
  1. Browser-tool output in <repo>/.playwright-mcp older than 2 hours.
  2. Artifact folders from the profile (`## Trackers` -> `Artifacts:` lines with a path in backticks):
     top-level entries not modified for 30 days whose name does not match the tag or plan of an open task.
     A zone is refused if it is the repo root, the home folder, `/`, a top-level folder such as ~/Desktop,
     an ancestor of the repo, or a folder inside the repo that git does not ignore as a whole.
  3. Binary (non-.md) files in <plans>/<task folder>/ of tasks that are no longer in the tracker
     (closed), older than 1 day, not referenced by name from live docs. Open tasks are not touched.
If no tracker file exists or one cannot be read, zones 2-3 are skipped (nothing is known about open tasks).
Profile: `.claude/checkride.md`; without it the defaults are `TODO.md` and `.claude/plans`.

Usage: python3 clean_artifacts.py [--root <repo>] [--apply]
Without --apply it is a dry run. --apply needs a trash command (`trash`, `gio trash` or `trash-put`);
without one it deletes nothing. The last line is a summary for /checkride:save.
Python 3.8+, standard library only.
"""
import os
import re
import shutil
import subprocess
import sys
import time

HOUR, DAY = 3600, 86400
HOME = os.path.realpath(os.path.expanduser("~"))


def arg(name):
    i = sys.argv.index(name) + 1 if name in sys.argv else 0
    return sys.argv[i] if 0 < i < len(sys.argv) and not sys.argv[i].startswith("--") else None


ROOT = os.path.realpath(arg("--root") or subprocess.run(["git", "rev-parse", "--show-toplevel"],
                                                         capture_output=True, text=True).stdout.strip() or ".")


def git(*a):
    return subprocess.run(["git", "-C", ROOT, "-c", "core.quotepath=off", *a], capture_output=True, text=True)


def profile():
    """Returns (tracker files, plans folder, artifact zones)."""
    p = os.path.join(ROOT, ".claude/checkride.md")
    if not os.path.exists(p):
        return ["TODO.md"], ".claude/plans", []
    t = open(p, encoding="utf-8", errors="ignore").read()
    m = re.search(r"^## Trackers\n(.*?)(?=^## |\Z)", t, re.M | re.S)
    sec = m.group(1) if m else ""

    def paths(keys):
        out = []
        for line in re.findall(rf"^- (?:{keys}):(.*)$", sec, re.M):
            if line.strip().startswith("<"):  # placeholder line from the template
                continue
            out += [x for x in re.findall(r"`([^`]+)`", line) if "<" not in x]
        return out

    trackers = paths("Tracker|Priorities|Backlog") or ["TODO.md"]
    plans = (paths("Plans") or [".claude/plans"])[0]
    return trackers, plans, paths("Artifacts")


def open_tags(trackers):
    """Tags and plan names of open tasks; None if any tracker file cannot be read."""
    out, found = set(), False
    for f in trackers:
        path = os.path.join(ROOT, f)
        if not os.path.exists(path):
            continue
        found = True
        try:
            txt = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            return None
        out |= {x.lower() for x in re.findall(r"\*\*([A-Z][A-Z0-9-]{2,})\*\*", txt)}
        out |= {os.path.basename(r)[:-3].lower() for r in re.findall(r"`([^`]+\.md)`", txt)}
    return out if found else None


def live_text():
    """Text of live docs: a binary someone links to by name is kept."""
    out = []
    for f in git("ls-files").stdout.split("\n"):
        if f.endswith((".md", ".ts", ".js", ".mjs", ".json", ".py", ".html", ".css")) and "/archive/" not in f:
            try:
                out.append(open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read())
            except OSError:
                pass
    return "\n".join(out)


def tracked():
    return {os.path.join(ROOT, p) for p in git("ls-files", "-z").stdout.split("\0") if p}


def safe_zone(z):
    """None if the zone may be cleaned, otherwise the reason it is refused."""
    z = os.path.realpath(os.path.expanduser(z) if z.startswith("~") else os.path.join(ROOT, z))
    if z in ("/", HOME, ROOT):
        return z, "zone is the repo root, the home folder or /"
    if os.path.dirname(z) in ("/", HOME):
        return z, "zone is a top-level folder (like ~/Desktop) - use a dedicated subfolder"
    if ROOT.startswith(z + os.sep):
        return z, "zone contains the repo"
    if z.startswith(ROOT + os.sep) and git("check-ignore", "-q", z).returncode != 0:
        return z, "zone is inside the repo and not ignored by git"
    return z, None


def walk(zone, age, keep, now, only_binary=False):
    out = []
    for dp, _, fs in os.walk(zone):
        for f in fs:
            p = os.path.join(dp, f)
            if only_binary and f.endswith(".md"):
                continue
            st = os.lstat(p)
            if now - st.st_mtime > age and p not in keep:
                out.append(p)
    return out


def newest(path):
    m = os.lstat(path).st_mtime
    for dp, ds, fs in os.walk(path):
        for x in fs + ds:
            try:
                m = max(m, os.lstat(os.path.join(dp, x)).st_mtime)
            except OSError:
                pass
    return m


def trash_cmd():
    for c in (["trash"], ["gio", "trash"], ["trash-put"]):
        if shutil.which(c[0]):
            return c
    return None


def main():
    apply = "--apply" in sys.argv
    now, keep = time.time(), tracked()
    trackers, plans, zones = profile()
    live = open_tags(trackers)
    groups, notes = [], []  # (name, [paths])

    pw = os.path.join(ROOT, ".playwright-mcp")
    if os.path.isdir(pw):
        groups.append((".playwright-mcp (2h+)", walk(pw, 2 * HOUR, keep, now)))

    if live is None:
        notes.append("tracker missing or unreadable - artifact zones and plan folders skipped")
    else:
        for z in zones:
            path, why = safe_zone(z)
            if why:
                notes.append(f"zone `{z}` refused: {why}")
                continue
            if not os.path.isdir(path):
                continue
            old = [os.path.join(path, d) for d in os.listdir(path)
                   if d.lower() not in live and not any(t in d.lower() for t in live if len(t) > 6)
                   and now - newest(os.path.join(path, d)) > 30 * DAY
                   and os.path.join(path, d) not in keep]
            groups.append((f"{z} (30+ days, no open task)", old))
        pdir = os.path.join(ROOT, plans)
        if os.path.isdir(pdir):
            blob = live_text()
            for d in os.listdir(pdir):
                full = os.path.join(pdir, d)
                if (d == "archive" or not os.path.isdir(full) or d.lower() in live
                        or any(d.lower().startswith(t) for t in live if len(t) > 6) or f"{plans}/{d}/" in blob):
                    continue
                files = [p for p in walk(full, DAY, keep, now, only_binary=True) if os.path.basename(p) not in blob]
                groups.append((f"{plans}/{d} (closed task, binaries)", files))

    for n in notes:
        print(f"  ⚠️ {n}")
    picked = [(n, fs) for n, fs in groups if fs]
    if not picked:
        print("🧹 artifacts: clean")
        return 0
    total = sum(len(fs) for _, fs in picked)
    for n, fs in picked:
        print(f"  {n}: {len(fs)}")
    if not apply:
        print(f"🧹 artifacts: {total} - dry run, nothing changed (--apply moves them to the trash)")
        return 0
    cmd = trash_cmd()
    if not cmd:
        print("🧹 artifacts: no trash command (trash / gio trash / trash-put) - nothing deleted", file=sys.stderr)
        return 1
    paths = [p for _, fs in picked for p in fs]
    for i in range(0, len(paths), 200):
        try:
            subprocess.run([*cmd, *paths[i:i + 200]], check=True)
        except (subprocess.CalledProcessError, OSError) as e:
            print(f"🧹 artifacts: trash command failed ({e}) - stopped", file=sys.stderr)
            return 1
    print(f"🧹 artifacts: {total} → trash")
    return 0


if __name__ == "__main__":
    sys.exit(main())
