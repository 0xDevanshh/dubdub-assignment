"""No network. Every item here is made up."""
import json
from datetime import datetime, timezone

import pytest

import news

DAY = "2026-12-08"


def item(**changes):
    base = {"id": "sport/a", "type": "article", "sectionId": "sport", "webUrl": "https://example.com/a",
            "webPublicationDate": "2026-12-08T10:00:00Z", "tags": [],
            "fields": {"headline": "A headline", "bodyText": "word " * 300}}
    return {**base, **changes}


@pytest.mark.parametrize("section,topic", [
    ("sport", "sports"), ("football", "sports"), ("film", "entertainment"), ("music", "entertainment"),
    ("politics", "current_affairs"), ("business", "current_affairs"), ("technology", "current_affairs"),
    ("science", "current_affairs"),
    ("food", "other"), ("a-brand-new-section", "other")])
def test_topic_mapping(section, topic):
    assert news.topic_of(section) == topic


@pytest.mark.parametrize("stamp,expected", [
    ("2026-12-08T00:00:00Z", DAY), ("2026-12-08T23:59:59Z", DAY),
    ("2026-12-09T00:30:00+01:00", DAY),          # still the 8th in UTC
    ("2026-12-08T23:30:00-05:00", "2026-12-09")])
def test_utc_date(stamp, expected):
    assert news.utc_date(stamp) == expected


@pytest.mark.parametrize("changes,reason", [
    ({}, None),
    ({"webPublicationDate": "2026-12-09T00:00:00Z"}, "wrong UTC date"),
    ({"type": "liveblog"}, "live blog"),
    ({"type": "crossword"}, "crossword"),
    ({"tags": [{"id": "tone/quizzes"}]}, "quiz"),
    ({"type": "gallery"}, "gallery"),
    ({"tags": [{"id": "tone/advertisement-features"}]}, "paid advert"),
    ({"sectionId": "gnm-press-office"}, "Guardian notice"),
    ({"fields": {"headline": "Corrections and clarifications", "bodyText": "word " * 200}}, "Guardian notice"),
    ({"type": "video"}, "not an article (video)"),
    ({"fields": {"headline": "Short", "bodyText": "too short"}}, "under 150 words")])
def test_filters(changes, reason):
    assert news.drop_reason(item(**changes), DAY, 150) == reason


def test_unfinished_day_is_refused():
    with pytest.raises(ValueError, match="has not ended"):
        news.require_finished_day(DAY, datetime(2026, 12, 8, 23, 59, 59, tzinfo=timezone.utc))
    news.require_finished_day(DAY, datetime(2026, 12, 9, tzinfo=timezone.utc))
    with pytest.raises(ValueError, match="has not ended"):
        news.get_pool("2999-01-01")


def test_pool_hash_survives_reload_and_catches_edits(tmp_path):
    pool = news.build_pool(DAY, [item(), item(id="sport/b", type="liveblog")], 150)
    assert (len(pool["articles"]), pool["dropped"]) == (1, {"live blog": 1})
    path = tmp_path / "pool.json"
    path.write_text(json.dumps(pool))
    assert news.load_pool(path)["hash"] == pool["hash"]
    pool["articles"][0]["body"] += " edited"
    path.write_text(json.dumps(pool))
    with pytest.raises(RuntimeError, match="hash mismatch"):
        news.load_pool(path)
