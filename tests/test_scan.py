"""The pre-push scan, on a throwaway repository with invented content."""
import subprocess

import pytest

from hooks import scan

STORY = "once upon a time ten invented words stood in one row here"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=none", *args],
                              cwd=tmp_path, capture_output=True, text=True, check=True).stdout.strip()

    def commit(name, text, message="Add a file"):
        (tmp_path / name).write_text(text)
        git("add", "-f", name)
        git("commit", "-qm", message)
        return git("rev-parse", "HEAD")
    git("init", "-qb", "main")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(scan, "get_key", lambda name: "invented-key-123")
    monkeypatch.setattr(scan, "article_phrases", lambda: scan.phrases(STORY))
    return git, commit


def line(ref, sha):
    return f"refs/heads/{ref} {sha} refs/heads/{ref} {'0' * 40}\n"


def test_it_scans_the_branch_being_pushed_not_the_one_checked_out(repo, capsys):
    git, commit = repo
    clean = commit("a.txt", "fine")
    git("checkout", "-qb", "other")
    bad = commit("b.txt", STORY)
    git("checkout", "-q", "main")
    assert scan.main([line("main", clean)]) == 0
    assert scan.main([line("other", bad)]) == 1
    out = capsys.readouterr().out
    assert "refs/heads/other" in out and "article text" in out and STORY not in out


@pytest.mark.parametrize("name,text,message", [
    ("a.txt", "x invented-key-123 y", "Add a file"), (".env", "A=b", "Add a file"),
    ("a.txt", "fine", "Add a file\n\nCo-Authored-By: someone")])
def test_it_stops_keys_env_files_and_attribution(repo, name, text, message):
    _, commit = repo
    assert scan.main([line("main", commit(name, text, message))]) == 1


def test_deleting_a_branch_needs_no_scan():
    assert scan.pushed([line("old", "0" * 40)]) == []
