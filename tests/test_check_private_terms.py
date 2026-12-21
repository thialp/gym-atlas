"""tools/check_private_terms.py, run on throwaway repos with made-up terms."""
import os
import subprocess
import sys

from gym_atlas.build import REPO_ROOT

TOOL = REPO_ROOT / "tools" / "check_private_terms.py"


def _repo(tmp_path, files, message="first commit"):
    repo = tmp_path / "repo"
    repo.mkdir()
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(git + ["init", "-q"], check=True)
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-q", "-m", message], check=True)
    return repo


def _terms(tmp_path, lines):
    p = tmp_path / "terms.txt"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


def _run(repo, *args, env_terms=None):
    env = dict(os.environ)
    env.pop("GYM_ATLAS_PRIVATE_TERMS_FILE", None)
    if env_terms:
        env["GYM_ATLAS_PRIVATE_TERMS_FILE"] = str(env_terms)
    return subprocess.run([sys.executable, str(TOOL), "--repo", str(repo), *args],
                          capture_output=True, text=True, env=env)


def test_skips_without_terms_file(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    r = _run(repo)
    assert r.returncode == 0
    assert r.stdout.strip() == "private-term check skipped: no terms file"


def test_clean_repo_passes(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    r = _run(repo, "--terms", str(_terms(tmp_path, ["Exampleville"])))
    assert r.returncode == 0
    assert "0 hits in 0 tracked files; 0 hits in 0 commit messages" in r.stdout


def test_word_hit_in_file_is_case_insensitive_and_not_printed(tmp_path):
    repo = _repo(tmp_path, {"docs/a.md": "We met at EXAMPLEVILLE Fitness.\nexampleville again"})
    r = _run(repo, env_terms=_terms(tmp_path, ["Exampleville"]))
    assert r.returncode == 1
    assert "2 hit(s): docs/a.md" in r.stdout
    assert "exampleville" not in r.stdout.lower()


def test_regex_term(tmp_path):
    repo = _repo(tmp_path, {"a.csv": "id\nZQ-001\nZQ-002\nzq001\n"})
    r = _run(repo, "--terms", str(_terms(tmp_path, ["re:\\bzq-\\d+"])))
    assert r.returncode == 1
    assert "2 hit(s): a.csv" in r.stdout
    assert "zq" not in r.stdout.lower()


def test_commit_message_hit(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"}, message="add Exampleville data")
    r = _run(repo, "--terms", str(_terms(tmp_path, ["exampleville"])))
    assert r.returncode == 1
    assert "1 hits in 1 commit messages" in r.stdout
    assert "exampleville" not in r.stdout.lower()


def test_exclude_skips_one_path(tmp_path):
    repo = _repo(tmp_path, {"third_party.json": "exampleville", "b.txt": "fine"})
    terms = str(_terms(tmp_path, ["exampleville"]))
    assert _run(repo, "--terms", terms).returncode == 1
    r = _run(repo, "--terms", terms, "--exclude", "third_party.json")
    assert r.returncode == 0
    assert "1 files excluded" in r.stdout


def test_missing_terms_file_fails(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    r = _run(repo, "--terms", str(tmp_path / "nope.txt"))
    assert r.returncode == 1


def _twbx(tmp_path, members, name="book.twbx"):
    import zipfile
    p = tmp_path / name
    with zipfile.ZipFile(p, "w") as z:
        for member, data in members.items():
            z.writestr(member, data)
    return p


def test_twbx_scan_counts_hits(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    book = _twbx(tmp_path, {"book.twb": "<workbook>fine</workbook>",
                            "Data/notes.csv": "id,name\n1,Zorblatt\n",
                            "Image/pic.png": b"zorblatt"})
    r = _run(repo, "--terms", str(_terms(tmp_path, ["zorblatt"])), "--twbx", str(book))
    assert r.returncode == 1
    assert f"1 hit(s): {book}:Data/notes.csv" in r.stdout
    assert "pic.png" not in r.stdout
    assert "zorblatt" not in r.stdout.lower().replace("book.twbx", "")


def test_twbx_clean_passes(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    book = _twbx(tmp_path, {"book.twb": "<workbook>fine</workbook>"})
    r = _run(repo, "--terms", str(_terms(tmp_path, ["zorblatt"])), "--twbx", str(book))
    assert r.returncode == 0
    assert "0 hits in 0 packaged members" in r.stdout


def test_plain_twb_scanned_as_one_file(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    twb = tmp_path / "plain.twb"
    twb.write_text("<workbook>zorblatt zorblatt</workbook>", encoding="utf-8")
    r = _run(repo, "--terms", str(_terms(tmp_path, ["zorblatt"])), "--twbx", str(twb))
    assert r.returncode == 1
    assert f"2 hit(s): {twb}" in r.stdout


def test_twbx_only_skips_repo_scan(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "zorblatt"})
    book = _twbx(tmp_path, {"book.twb": "<workbook>fine</workbook>"})
    terms = str(_terms(tmp_path, ["zorblatt"]))
    assert _run(repo, "--terms", terms, "--twbx", str(book)).returncode == 1
    r = _run(repo, "--terms", terms, "--twbx", str(book), "--twbx-only")
    assert r.returncode == 0
    assert "tracked files" not in r.stdout


def test_twbx_scans_tds_member_and_member_names(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    book = _twbx(tmp_path, {"book.twb": "<workbook/>",
                            "Data/source.tds": "<datasource>zorblatt</datasource>",
                            "Data/zorblatt names.dat": "fine",
                            "Image/pic.png": b"zorblatt"})
    r = _run(repo, "--terms", str(_terms(tmp_path, ["zorblatt"])), "--twbx", str(book))
    assert r.returncode == 1
    assert f"1 hit(s): {book}:Data/source.tds" in r.stdout
    assert "1 binary members not scanned" in r.stdout
    assert f"1 hit(s): {book}: member #2 name" in r.stdout
    assert "zorblatt" not in r.stdout.lower().replace("zorblatt names", "").replace(str(book).lower(), "")
    assert "names.dat" not in r.stdout


def test_twbx_with_no_text_members_fails(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    book = _twbx(tmp_path, {"Image/pic.png": b"x"})
    r = _run(repo, "--terms", str(_terms(tmp_path, ["zorblatt"])), "--twbx", str(book))
    assert r.returncode == 1
    assert "no text members" in r.stdout


def test_each_twbx_needs_text_members(tmp_path):
    repo = _repo(tmp_path, {"a.txt": "hello"})
    good = _twbx(tmp_path, {"book.twb": "<workbook/>"}, "good.twbx")
    empty = _twbx(tmp_path, {"Image/pic.png": b"x"}, "empty.twbx")
    r = _run(repo, "--terms", str(_terms(tmp_path, ["zorblatt"])), "--twbx", str(good), "--twbx", str(empty))
    assert r.returncode == 1
    assert "no text members" in r.stdout


def test_repo_scan_opens_tracked_archives(tmp_path):
    """a tracked .twbx or .zip is scanned member by member, without --twbx (review M8)"""
    import zipfile
    repo = _repo(tmp_path, {"README.md": "clean\n"})
    for name in ("book.twbx", "files.zip"):
        with zipfile.ZipFile(repo / name, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("Book.twb", "<workbook>plantedword</workbook>")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "archives"], check=True)
    r = _run(repo, "--terms", str(_terms(tmp_path, ["plantedword"])))
    assert r.returncode == 1
    assert "book.twbx:Book.twb" in r.stdout and "files.zip:Book.twb" in r.stdout
    assert "plantedword" not in r.stdout
