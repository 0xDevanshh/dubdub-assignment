"""Stops a push that holds an API key, .env, cached news, article text or an attribution line.

It scans every file in every commit of the branches and tags being pushed, read from Git's own
list, so it cannot check the wrong branch. Prints file names only, never a secret or article text.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from settings import KEY_NAMES, get_key

PHRASE = 10  # this many article words in a row count as article text


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def phrases(text):
    words = text.split()
    return {tuple(words[i:i + PHRASE]) for i in range(len(words) - PHRASE + 1)}


def article_phrases():
    """Headlines are allowed, because the puzzle format needs source titles."""
    bodies, headlines = set(), set()
    for path in (ROOT / "cache" / "news").glob("pool-*.json"):
        for a in json.loads(path.read_text(encoding="utf-8"))["articles"]:
            bodies |= phrases(a["body"])
            headlines |= phrases(a["headline"])
    return bodies - headlines


def pushed(lines):
    """[(name, commit)] from Git's lines: local ref, local id, remote ref, remote id. Deletions are skipped."""
    rows = [line.split() for line in lines if line.strip()]
    return [(r[0], r[1]) for r in rows if set(r[1]) != {"0"}]


def problems(commit, keys, articles):
    bad, count = [], 0
    for line in git("rev-list", "--objects", commit).decode().splitlines():
        sha, _, path = line.partition(" ")
        if not path or git("cat-file", "-t", sha).strip() != b"blob":
            continue
        count += 1
        text = git("cat-file", "blob", sha).decode("utf-8", "replace")
        if any(k in text for k in keys) or re.search(r"gsk_[A-Za-z0-9]{20,}", text):
            bad.append((path, "API key"))
        if re.search(r"(^|/)\.env($|\.(?!example$))", path) or path.startswith(("cache/", ".venv/")) or path.endswith(".pdf"):
            bad.append((path, "forbidden file"))
        if phrases(text) & articles:
            bad.append((path, "article text"))
    messages = git("log", "--format=%B", commit).decode()
    if any(k in messages for k in keys):
        bad.append(("commit message", "API key"))
    if re.search(r"co-authored-by|generated with", messages, re.I):
        bad.append(("commit message", "attribution line"))
    return count, bad


def main(lines):
    keys, articles, failed = [get_key(k) for k in KEY_NAMES], article_phrases(), False
    if not articles:
        print("pre-push scan: no cached news here to compare with, so article text cannot be checked")
        return 1
    done = {}
    for name, commit in pushed(lines):
        if commit not in done:
            done[commit] = problems(commit, keys, articles)
        count, bad = done[commit]
        print(f"pre-push scan of {name} ({commit[:7]}): {count} files, {bad or 'CLEAN'}")
        failed |= bool(bad)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.stdin.readlines()))
