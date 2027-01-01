"""The report over both evaluations, with FAKE logs of invented scores. Nothing here is a result."""
import json

import pytest

import rates
from combine import evaluations as combine

BANNER = "FAKE TEST DATA: invented scores. Not a result."


def fake_log(days, scores, **more):
    """scores: creator -> words solved in every one of its games."""
    items = {f"{creator}-{day}": {
        "creator": creator, "news_date": day,
        "games": {f"{p}|{r}": {"persona": p, "words_solved": n, "gave_up": False}
                  for p in rates.PERSONA_TOPICS for r in range(3)}} for creator, n in scores.items() for day in days}
    return {"days": days, "finished": "FAKE", "code": "c", "player_hash": "h", "model_digest": "d",
            "learned_state": "s", "items": items, **more}


def write(folder, log):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "evaluation.json").write_text(json.dumps(log))


@pytest.fixture
def logs(tmp_path):
    """As --fresh leaves them: the first evaluation moved aside, the second one current."""
    write(tmp_path / "earlier-FAKE", fake_log(combine.FIRST, {"v0": 3, "table_only": 4, "full": 5}))
    write(tmp_path, fake_log(combine.SECOND, {"v0": 6, "table_only": 8, "full": 2}))
    return tmp_path


def test_first_new_and_all_days_are_reported_separately(logs):
    text = combine.combine(logs, BANNER)
    first, new, both = text.split("\n## ")[1:]
    assert BANNER in text
    assert first.startswith("First 3 days") and "2026-12-28" not in first
    assert new.startswith("New 3 days") and "2026-12-21" not in new
    assert both.startswith("All 6 days") and all(d in both for d in combine.FIRST + combine.SECOND)
    assert "| v0 | 0 of 27 (0%) | 2.0 | 3.0 | 0 of 9 (0%) |" in first
    assert "| full | 27 of 27 (100%) | 0.0 | 5.0 | 9 of 9 (100%) |" in first
    assert "| v0 | 27 of 27 (100%) | 0.0 | 6.0 | 9 of 9 (100%) |" in new
    assert "| full | 0 of 27 (0%) | 3.0 | 2.0 | 0 of 9 (0%) |" in new
    assert "| v0 | 27 of 54 (50%) | 1.0 | 4.5 | 9 of 18 (50%) |" in both
    assert "| table_only | 0 of 54 (0%) | 1.5 | 6.0 | 0 of 18 (0%) |" in both
    assert "| full | sports_fan | 9 of 18 (50%) | 1.5 | 3.5 | 0 |" in both


@pytest.mark.parametrize("change,why", [
    ({"finished": None}, "not finished"), ({"code": "other"}, "differ in code"),
    ({"learned_state": "other"}, "differ in learned_state"), ({"days": ["2026-12-28"]}, "found 0")])
def test_it_refuses_evaluations_that_do_not_belong_together(logs, change, why):
    write(logs, fake_log(combine.SECOND, {"v0": 6}, ) | change)
    with pytest.raises(SystemExit, match=why):
        combine.combine(logs)


def test_it_refuses_two_evaluations_of_the_same_days(logs):
    write(logs / "earlier-FAKE2", fake_log(combine.SECOND, {"v0": 6}))
    with pytest.raises(SystemExit, match="found 2"):
        combine.combine(logs)
