"""Checks the 24 hand-written player clues. Skipped if the development news is not cached."""
import json
import re
from collections import Counter
from pathlib import Path

import pytest

import news
from player import tokens

CLUES = json.loads((Path(__file__).parent / "player_clues.json").read_text(encoding="utf-8"))["clues"]


def test_four_clues_per_group():
    groups = Counter((c["topic"], c["where"]) for c in CLUES)
    assert len(groups) == 6 and set(groups.values()) == {4}
    assert {c["news_date"] for c in CLUES} == {"2026-12-08", "2026-12-09"}


@pytest.mark.parametrize("clue", CLUES, ids=lambda c: c["answer"])
def test_clue_is_what_it_claims(clue):
    if not news.pool_path(clue["news_date"]).exists():
        pytest.skip("development news not cached")
    articles = news.load_pool(news.pool_path(clue["news_date"]))["articles"]
    source = next(a for a in articles if a["url"] == clue["source"]["url"])
    answer = clue["answer"].lower()
    in_a_headline = any(answer in tokens(a["headline"]) for a in articles)
    assert source["topic"] == clue["topic"]
    assert answer in tokens(source["headline"] + " " + source["body"])
    assert in_a_headline == (clue["where"] == "headline")
    assert answer not in re.sub("[^a-z]", "", clue["clue"].lower())
