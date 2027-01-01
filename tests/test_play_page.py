"""The build script of play.html. No browser and no model needed."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "play"))
import build

SAMPLE = ROOT / "sample_puzzle.json"


def test_page_holds_the_puzzle_and_loads_nothing_from_outside():
    page = build.build([SAMPLE], True)
    data = json.loads(re.search(r'<script id="data"[^>]*>(.*?)</script>', page, re.S).group(1))
    assert data == {"sample": True, "puzzles": [json.loads(SAMPLE.read_text())]}
    assert not re.search(r'(src|href)="|@import|url\(', page.replace(json.dumps(data), ""))


def test_text_cannot_break_out_of_the_data(tmp_path):
    puzzle = json.loads(SAMPLE.read_text())
    puzzle["words"][0]["source"]["title"] = "</script><b>"
    (tmp_path / "p.json").write_text(json.dumps(puzzle))
    assert "</script><b>" not in build.build([tmp_path / "p.json"], False)


def test_a_puzzle_that_fails_the_checker_or_is_missing_is_refused(tmp_path):
    puzzle = json.loads(SAMPLE.read_text())
    puzzle["plays"] = []
    (tmp_path / "p.json").write_text(json.dumps(puzzle))
    for path in (tmp_path / "p.json", tmp_path / "none.json"):
        with pytest.raises(SystemExit):
            build.build([path], False)
