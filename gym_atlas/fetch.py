"""Fetch the free-exercise-db catalog (dist/exercises.json) at a pinned commit.

Only the JSON is downloaded; the dataset's images are never fetched. When
FEDB_SHA256 is set, the download must match it or nothing is written, so an
upstream change cannot silently change the catalog."""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

FEDB_REPO = "yuhonas/free-exercise-db"
FEDB_COMMIT = "30632a74c833842351bf7297010836ad34a04a09"
FEDB_SHA256 = "b273edc6a0297b12ea599112b22b384f947be3434649bc9202fb7a8f75c60a55"
FEDB_DEST = Path(__file__).resolve().parent.parent / "data/raw/free_exercise_db/exercises.json"


def fedb_url(commit: str) -> str:
    return f"https://raw.githubusercontent.com/{FEDB_REPO}/{commit}/dist/exercises.json"


def _download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as resp:
        return resp.read()


def fetch_free_exercise_db(commit: str, dest: str) -> str:
    """Download dist/exercises.json at commit to dest; return its sha256.
    Raises ValueError (and writes nothing) if FEDB_SHA256 is set and differs."""
    data = _download(fedb_url(commit))
    sha = hashlib.sha256(data).hexdigest()
    if FEDB_SHA256 and sha != FEDB_SHA256:
        raise ValueError(
            f"free-exercise-db checksum mismatch at {commit}: got {sha}, expected {FEDB_SHA256}")
    out = Path(dest)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    return sha


if __name__ == "__main__":
    print(fetch_free_exercise_db(FEDB_COMMIT, str(FEDB_DEST)))
    sys.exit(0)
