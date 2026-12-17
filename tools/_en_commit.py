#!/usr/bin/env python3
"""Commit explicit paths in sveta-en (never `git add -A`).

Usage: python3 tools/_en_commit.py <msgfile> <path> [<path> ...]
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args, check=True):
    p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    out = (p.stdout or "") + (p.stderr or "")
    print("$ %s\n%s" % (" ".join(args), out.strip()))
    if check and p.returncode != 0:
        sys.exit(p.returncode)
    return p


def main():
    if len(sys.argv) < 3:
        sys.exit("usage: _en_commit.py <msgfile> <path> [<path> ...]")
    msgfile = sys.argv[1]
    paths = sys.argv[2:]
    msg = open(os.path.join(ROOT, msgfile), encoding="utf-8").read().strip()
    run("git", "add", "-A", "--", *paths)
    run("git", "commit", "-m", msg)
    run("git", "log", "--oneline", "-1")
    run("git", "status", "--porcelain")


if __name__ == "__main__":
    main()
