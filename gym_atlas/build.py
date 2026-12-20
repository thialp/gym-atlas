"""Build the Gym Atlas DuckDB warehouse, run data tests, export marts."""
from __future__ import annotations

import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = REPO_ROOT / "sql"
SAMPLES_TOKEN = "__SAMPLES_DIR__"
REPO_TOKEN = "__REPO_ROOT__"


@dataclass
class DataTestResult:
    name: str
    failing_rows: int


def _resolve(path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else REPO_ROOT / p


def build_database(
    db_path: str | None = None, samples_dir: str = "data/samples"
) -> duckdb.DuckDBPyConnection:
    """Run every sql/**/*.sql file in path order. db_path None = in-memory.
    SQL files may use __SAMPLES_DIR__ (samples_dir) and __REPO_ROOT__ (the repo
    root), both replaced with absolute posix paths so builds work from any cwd."""
    con = duckdb.connect(db_path if db_path is not None else ":memory:")
    samples = _resolve(samples_dir).as_posix()
    for sql_file in sorted(SQL_DIR.rglob("*.sql")):
        sql = (
            sql_file.read_text(encoding="utf-8")
            .replace(SAMPLES_TOKEN, samples)
            .replace(REPO_TOKEN, REPO_ROOT.as_posix())
        )
        if sql.strip():
            con.execute(sql)
    return con


# A trailing ";" optionally followed by "--" comment lines, at the end of a file.
_TRAILING_SEMICOLON = re.compile(r";(?:\s*--[^\n]*)*\s*$")


def _wrap_count(sql: str) -> str:
    """Wrap one test file as a count. Each tests/sql file is a single SELECT
    (no other statements). The trailing ";" and any comments after it are
    dropped; the closing paren goes on its own line so a trailing comment
    without ";" cannot swallow it."""
    body = _TRAILING_SEMICOLON.sub("", sql.strip())
    return f"select count(*) from (\n{body}\n)"


def run_data_tests(
    con: duckdb.DuckDBPyConnection, tests_dir: str = "tests/sql"
) -> list[DataTestResult]:
    """Each <tests_dir>/*.sql is a single SELECT returning rule-breaking rows;
    zero rows = pass."""
    results = []
    for test_file in sorted(_resolve(tests_dir).glob("*.sql")):
        sql = test_file.read_text(encoding="utf-8")
        count = con.execute(_wrap_count(sql)).fetchone()[0]
        results.append(DataTestResult(name=test_file.stem, failing_rows=count))
    return results


def export_marts(con: duckdb.DuckDBPyConnection, out_dir: str = "marts") -> list[str]:
    """Write every table named mart_* to <out_dir>/<name>.csv; return the paths."""
    out = _resolve(out_dir)
    names = [
        r[0]
        for r in con.execute(
            "select table_name from information_schema.tables "
            "where table_name like 'mart\\_%' escape '\\' order by table_name"
        ).fetchall()
    ]
    if not names:
        return []
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in names:
        cur = con.execute(f'select * from "{name}"')
        header = [d[0] for d in cur.description]
        rows = cur.fetchall()
        path = out / f"{name}.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(rows)
        paths.append(str(path))
    return paths


def main(out_dir: str = "marts") -> int:
    con = build_database()
    results = run_data_tests(con)
    failed = [r for r in results if r.failing_rows > 0]
    for r in results:
        status = "FAIL" if r.failing_rows else "ok"
        print(f"{status:4} {r.name} ({r.failing_rows} failing rows)")
    paths = export_marts(con, out_dir)
    print(f"{len(results)} data tests, {len(failed)} failing; {len(paths)} marts exported")
    con.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
