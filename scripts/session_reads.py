#!/usr/bin/env python3
"""Which repo files sessions actually read: frequency and cost, from Claude Code transcripts.

Best effort: the transcript format and location are not a public API and may change.
Tested on macOS. Transcripts are looked up in
~/.claude/projects/<repo path with every non-alphanumeric character replaced by "-">/**/*.jsonl
(main sessions and subagents). Counts Read calls (full and ranged) and cat/sed/head/tail in Bash;
only text files inside the repo. Tokens ≈ full reads × bytes / 4 (ranged reads are not counted;
non-Latin text is under-estimated).

Usage: python3 session_reads.py [--root <repo>] [--days 31] [--top 25] [--path-prefix <folder>] [--unread <folder>]
  --unread <folder> - files in this folder (tracked by git) never read in the period: deletion candidates.
Python 3.8+, standard library only.
"""
import json
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

TEXT = (".md", ".json", ".jsonc", ".py", ".ts", ".js", ".mjs", ".sql", ".yaml", ".yml", ".sh", ".toml")
BASH_RE = re.compile(r"\b(?:cat|sed -n \S+|head(?: -n? ?\d+)?|tail(?: -n? ?\d+)?|wc -l)\s+([\w./~-]+\.(?:md|json|py|ts|js|sql|yaml|yml|jsonc|sh|toml))")


def arg(name, default=None):
    i = sys.argv.index(name) + 1 if name in sys.argv else 0
    return sys.argv[i] if 0 < i < len(sys.argv) and not sys.argv[i].startswith("--") else default


def main():
    root = Path(arg("--root") or subprocess.run(["git", "rev-parse", "--show-toplevel"],
                                                capture_output=True, text=True).stdout.strip() or ".").resolve()
    days, top, prefix = int(arg("--days", 31)), int(arg("--top", 25)), arg("--path-prefix", "")
    proj = Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))
    if not proj.exists():
        print(f"🛑 no transcripts found at {proj}")
        return 1
    cut, rs = time.time() - days * 86400, str(root) + "/"
    full, part, sess, n = defaultdict(int), defaultdict(int), defaultdict(set), 0
    for f in proj.rglob("*.jsonl"):
        if f.stat().st_mtime < cut:
            continue
        n += 1
        for line in f.open(encoding="utf-8", errors="ignore"):
            if '"tool_use"' not in line:
                continue
            try:
                o = json.loads(line)
            except ValueError:
                continue
            for c in (o.get("message") or {}).get("content") or []:
                if not isinstance(c, dict) or c.get("type") != "tool_use":
                    continue
                name, i = c.get("name"), c.get("input") or {}
                paths = []
                if name == "Read" and i.get("file_path"):
                    paths = [(i["file_path"], bool(i.get("offset") or i.get("limit")))]
                elif name == "Bash":
                    paths = [(m, True) for m in BASH_RE.findall(i.get("command", ""))]
                for p, partial in paths:
                    if p.startswith(rs):
                        p = p[len(rs):]
                    if p.startswith("/") or not p.endswith(TEXT) or not p.startswith(prefix):
                        continue
                    (part if partial else full)[p] += 1
                    sess[p].add(f.stem)
    rows = []
    for p in set(full) | set(part):
        try:
            size = (root / p).stat().st_size
        except OSError:
            continue
        rows.append((full[p] * size // 4, len(sess[p]), full[p], part[p], size // 1024, p))
    print(f"transcripts: {n} in {days} days · repo {root.name}")
    print("≈tokens full | sessions | full | part | KB | file")
    for r in sorted(rows, reverse=True)[:top]:
        print(f"{r[0]:>10} | {r[1]:>8} | {r[2]:>4} | {r[3]:>4} | {r[4]:>4} | {r[5]}")
    print("\nmost sessions:")
    for r in sorted(rows, key=lambda x: -x[1])[:top]:
        print(f"  {r[1]:>4} sessions · {r[4]:>4} KB · {r[5]}")
    un = arg("--unread")
    if un:
        files = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", "ls-files", un],
                               capture_output=True, text=True).stdout.split("\n")
        never = [f for f in files if f and f not in sess]
        print(f"\nnot read in {days} days in {un}: {len(never)}")
        for f in never:
            print("  ", f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
