"""Check that no private term is in the repo: tracked files and commit messages.

Maintainers keep a private terms file outside the repo, one term per line.
A plain line is a word or phrase, matched case-insensitively anywhere in the
text. A line starting with "re:" is a Python regular expression (also
case-insensitive). Blank lines and lines starting with "#" are skipped.

    GYM_ATLAS_PRIVATE_TERMS_FILE=/path/terms.txt python tools/check_private_terms.py
    python tools/check_private_terms.py --terms /path/terms.txt [--exclude PATH ...]

It scans every git-tracked file (as UTF-8, undecodable bytes replaced) and the
message of every commit reachable from HEAD. It prints only counts and file
paths, never the matched text or the terms, so its output is safe to share.
Exit code 1 when anything matches, 0 otherwise. With no terms file it prints
"private-term check skipped: no terms file" and exits 0.

--exclude PATH skips one tracked file (repeatable), for a third-party file
whose ordinary text happens to contain a term as part of a longer word.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ENV_VAR = "GYM_ATLAS_PRIVATE_TERMS_FILE"


def load_patterns(terms_path: Path) -> list[re.Pattern]:
    patterns = []
    for line in terms_path.read_text(encoding="utf-8").splitlines():
        term = line.strip()
        if not term or term.startswith("#"):
            continue
        if term.startswith("re:"):
            patterns.append(re.compile(term[3:], re.IGNORECASE))
        else:
            patterns.append(re.compile(re.escape(term), re.IGNORECASE))
    return patterns


def count_hits(text: str, patterns: list[re.Pattern]) -> int:
    return sum(len(p.findall(text)) for p in patterns)


def _git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True).stdout


def scan(repo: Path, patterns: list[re.Pattern], exclude: set[str]) -> tuple[dict[str, int], int, int]:
    """Return ({file path: hits}, commit-message hits, commits with a hit)."""
    file_hits = {}
    for raw in _git(repo, "ls-files", "-z").split(b"\0"):
        if not raw:
            continue
        rel = raw.decode("utf-8", "replace")
        if rel in exclude:
            continue
        path = repo / rel
        if not path.is_file():
            continue
        n = count_hits(path.read_bytes().decode("utf-8", "replace"), patterns)
        if n:
            file_hits[rel] = n
    msg_hits = commits_hit = 0
    has_head = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", "HEAD"],
                              capture_output=True).returncode == 0
    if has_head:
        log = _git(repo, "log", "--format=%B%x00").decode("utf-8", "replace")
        for message in log.split("\0"):
            n = count_hits(message, patterns)
            msg_hits += n
            commits_hit += 1 if n else 0
    return file_hits, msg_hits, commits_hit


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--terms", help=f"terms file (default: ${ENV_VAR})")
    ap.add_argument("--exclude", action="append", default=[], metavar="PATH",
                    help="tracked file path to skip (repeatable)")
    ap.add_argument("--repo", default=".", help="repository to scan (default: current directory)")
    args = ap.parse_args(argv)

    terms = args.terms or os.environ.get(ENV_VAR)
    if not terms:
        print("private-term check skipped: no terms file")
        return 0
    terms_path = Path(terms)
    if not terms_path.is_file():
        print("private-term check failed: terms file not found")
        return 1
    patterns = load_patterns(terms_path)
    file_hits, msg_hits, commits_hit = scan(Path(args.repo), patterns, set(args.exclude))
    for rel, n in sorted(file_hits.items()):
        print(f"{n} hit(s): {rel}")
    print(f"{len(patterns)} terms; {sum(file_hits.values())} hits in {len(file_hits)} tracked files; "
          f"{msg_hits} hits in {commits_hit} commit messages; {len(args.exclude)} files excluded")
    return 1 if file_hits or msg_hits else 0


if __name__ == "__main__":
    sys.exit(main())
