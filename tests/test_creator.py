"""Creator rules with invented articles, clues and rates. No network, no model."""
from collections import Counter

import pytest

import creator
import grid
import rates
from check_puzzle import check
from tests.fixtures import TEST_WORDS

ARTICLE = {"id": "a1", "headline": "Lindqvist wins the Nordic regatta", "topic": "sports", "section": "sport",
           "tones": ["news"], "word_count": 30, "url": "https://example.com/a", "published_date": "2000-01-01",
           "body": "Rower Maja Lindqvist retired after the race. “It was a café-crème finish,” she said in Oslo."}


def candidate(answer="OSLO", clue="Nordic capital where a rower spoke",
              sentence="Rower Maja Lindqvist retired after the race."):
    return {"answer": answer, "clue": clue, "sentence": sentence}


@pytest.mark.parametrize("c,reason", [
    (candidate(), None),
    (candidate(sentence='"It was a cafe-creme finish," she said in Oslo.'), None),  # quotes and accents may differ
    (candidate("MAJA LINDQVIST"), "answer is not one word of 3-9 letters"),
    (candidate("TV"), "answer is not one word of 3-9 letters"),
    (candidate("GOLD"), "duplicate answer"),
    (candidate("BERGEN"), "answer is not a word in the article"),
    (candidate("LIND"), "answer is not a word in the article"),
    (candidate(sentence="Rower Maja Lindqvist retired before the race."), "supporting sentence is not in the article"),
    (candidate(clue="Rower's c-o-s-l-o-w finish"), "clue contains the answer"),
    (candidate("RETIRED", "What a rower who retires has done"), "clue contains another form of the answer")])
def test_filters(c, reason):
    assert creator.filter_reason(c, ARTICLE, {"GOLD"}) == reason


def test_unknown_article_is_dropped():
    assert creator.filter_reason(candidate(), None, set()) == "unknown article number"


@pytest.mark.parametrize("answer,clue,found", [
    ("ACTOR", "Worker in a factory", None), ("ITALY", "Italian home", "italian"), ("STRIKE", "Striking workers", "striking"),
    ("GOAL", "What a keeper hates", None), ("MINISTER", "Head of a ministry", "ministry")])
def test_another_form(answer, clue, found):
    assert creator.another_form(answer, clue) == found


def test_answer_inside_a_longer_clue_word_is_caught():
    assert creator.filter_reason(candidate("RACE", "Bracelet prize"), ARTICLE, set()) == "clue contains the answer"


def test_reading_prefers_news_and_mixes_sections():
    def a(name, section, *tones):
        return {**ARTICLE, "id": name, "section": section, "tones": list(tones)}
    pool = [a("review", "sport", "reviews"), a("opinion-news", "sport", "news", "comment"), a("feature", "sport", "features"),
            a("n1", "sport", "news"), a("n2", "sport", "news"), a("f1", "football", "matchreports"),
            a("obit", "sport", "obituaries"), {**a("film", "film", "news"), "topic": "entertainment"}]
    assert [x["id"] for x in creator.reading_order(pool, "sports")] == ["f1", "n1", "n2", "feature", "opinion-news", "review"]


def pool_of_candidates():
    """36 candidates: 12 per topic, all tags and styles, two per article."""
    out = []
    for i, word in enumerate(TEST_WORDS[:36]):
        out.append({"answer": word, "clue": "???", "topic": creator.MAIN_TOPICS[i % 3], "article": f"art{i // 6}-{i % 3}",
                    "tag": rates.TAGS[(i // 3) % 2], "style": rates.STYLES[(i // 6) % 3]})
    return out


def picked(table, attempts=1500):
    candidates = {c["answer"]: c for c in pool_of_candidates()}
    result = creator.choose_layout(list(candidates.values()), table, "2000-01-01", attempts)
    return result, [candidates[w["answer"]] for w in result.layout.words]


def test_quality_rules_hold_in_the_chosen_layout():
    _, words = picked(rates.new_state()["table"])
    topics = Counter(w["topic"] for w in words)
    assert set(topics) == set(creator.MAIN_TOPICS) and max(topics.values()) <= 4
    assert max(Counter(w["article"] for w in words).values()) <= 2


def test_rules_refuse_bad_mixes_and_clues_that_name_another_answer():
    good = [{"topic": t, "article": str(i), "answer": a, "clue": "???"} for i, (t, a) in enumerate(zip(
        ["sports"] * 3 + ["entertainment"] * 3 + ["current_affairs"] * 2, TEST_WORDS))]
    assert creator.allowed(good)
    assert not creator.allowed([{**w, "topic": "sports"} if w["topic"] == "current_affairs" else w for w in good])
    assert not creator.allowed([{**w, "article": "same"} if i < 3 else w for i, w in enumerate(good)])
    assert not creator.allowed([{**good[0], "clue": f"Rival of the {good[1]['answer'].lower()}"}] + good[1:])


def test_changing_the_rates_changes_the_winner():
    base = rates.new_state()["table"]
    made_up = rates.new_state()["table"]
    for key, c in made_up.items():  # invented: headline words always solved, body words never
        c["tried"], c["solved"] = 50, 50 if "|headline|" in key else 0
    result0, words0 = picked(base)
    result1, words1 = picked(made_up)
    assert result0.layout != result1.layout
    assert rates.target_score(made_up, words1) > rates.target_score(made_up, words0)
    assert sum(w["tag"] == "headline" for w in words1) in (5, 6)


def test_v0_layouts_tie_so_topic_mix_decides():
    result, words = picked(rates.new_state()["table"])
    assert sorted(Counter(w["topic"] for w in words).values()) == [2, 3, 3]
    assert result.score[0] == pytest.approx(rates.target_score(rates.new_state()["table"], words))


def test_no_allowed_layout_fails_clearly(monkeypatch):
    monkeypatch.setattr(creator, "allowed", lambda words: False)
    real = grid.find_best
    monkeypatch.setattr(creator.grid, "find_best", lambda *a, **k: real(*a, **{**k, "time_limit": 0.3}))
    with pytest.raises(grid.NoLayoutFound):
        creator.choose_layout(pool_of_candidates(), rates.new_state()["table"], "2000-01-01", 50)


def test_dummy_plays_are_never_saved_in_the_puzzle():
    result, words = picked(rates.new_state()["table"])
    puzzle = {"puzzle_id": "test", "news_date": "2000-01-01", "grid": list(result.layout.grid), "plays": [],
              "words": [{**w, "clue": "???", "topic": "other", "source": {"title": "t", "url": "http://x",
                         "published_date": "2000-01-01"}} for w in result.layout.words]}
    assert check(creator.with_dummy_plays(puzzle)) == []
    assert puzzle["plays"] == []


def test_prompts_hold_no_solve_rates_or_personas():
    for prompt in (creator.CREATOR_PROMPT, creator.QUALITY_PROMPT):
        for banned in ("solve rate", "persona", "sports fan", "easier", "harder", "easy", "difficult"):
            assert banned not in prompt.lower()


def test_clue_text_is_tidied():
    assert creator.tidy_clue("Heavy\u2011weight\u202fchampion  returns.") == "Heavy-weight champion returns"


@pytest.mark.parametrize("headline,words", [
    ("Comic legend dies aged 69", ["dies"]), ("Man charged with domestic violence murder", ["murder", "violence"]),
    ("Retailer hit by second cyber-attack", []), ("Deadline looms for skilled workers", []),
    ("United’s attack finds its killer instinct", ["killer"])])
def test_tragic_words_match_whole_words_only(headline, words):
    assert creator.tragic_words(headline) == words


def test_tragic_stories_leave_room_for_others():
    pool = [{**ARTICLE, "id": "sad", "headline": "Star dies at home"}, {**ARTICLE, "id": "fine"}]
    assert [a["id"] for a in creator.reading_order(pool, "sports")] == ["fine"]


def test_a_clue_naming_another_candidate_is_kept():
    named = candidate(clue="Nordic capital where Lindqvist spoke")
    assert creator.filter_reason(named, ARTICLE, {"LINDQVIST"}) is None


class FakeQuality(creator.Creator):
    def __init__(self, replies):
        self.cfg = {"quality_batch": 10, "excerpt_words": 80}
        self.articles, self.notes, self.asked = {"a1": ARTICLE}, [], []
        self.replies, self.repeat = iter(replies), 0
        self.llm = self

    def ask_json(self, role, messages, schema, repeat=0):
        text = messages[1]["content"]
        assert text.count("ARTICLE:") == 1 and ARTICLE["headline"] in text and "Rower Maja" in text
        self.asked.append([int(x.split()[1]) for x in text.splitlines() if x.startswith("id ")])
        return {"data": {"items": [{"id": i, "reason": "r", "pass": ok} for i, ok in next(self.replies)]}}


def items(n):
    return [{**candidate(), "id": i, "article": "a1", "dropped": None} for i in range(1, n + 1)]


def test_quality_batches_reask_only_for_missing_items():
    fake, batch = FakeQuality([[(1, True), (1, False), (2, False), (99, True)], [(3, True)]]), items(4)
    fake.quality_check(batch)
    assert fake.asked == [[1, 2, 3, 4], [3, 4]]
    assert [c["dropped"] for c in batch] == [None, "quality check", None, "quality check left it unjudged"]


def test_quality_batches_hold_at_most_ten():
    fake = FakeQuality([[(i, True) for i in range(1, 11)], [(i, True) for i in range(11, 13)]])
    fake.quality_check(items(12))
    assert [len(a) for a in fake.asked] == [10, 2]


# ---------- clue rules added after the loop ----------

def story(body, headline="An invented headline"):
    return {**ARTICLE, "headline": headline, "body": body}


@pytest.mark.parametrize("answer,clue,body,rule", [
    ("OSLO", "City in the lead, according to the report", "Oslo leads.", "clue refers to its source"),
    ("OSLO", "City that reported a lead and headlines a festival", "Oslo leads.", None),
    ("VOSS", "Former mayor of Oslo", "Mayor Voss spoke in Oslo.", "clue says former, the article does not"),
    ("VOSS", "Former Oslo mayor", "Ada Voss spoke. The former Oslo mayor was calm.", None),
    ("VOSS", "Former Oslo mayor", "Mayor Voss met a former rower.", "clue says former, the article does not"),
    ("VOSS", "Rower who met an ex-champion", "Voss met a former champion.", None),
    ("VOSS", "Mayor who rows", "Ada Voss rows.", "clue gives an office the article does not"),
    ("VOSS", "Premier who rows", "Ada Voss rows. The PM was calm.", None),
    ("VOSS", "PM who rows", "Ada Voss, the prime minister, rows.", None),
    ("VOSS", "Chef on television at 8 pm", "Ada Voss cooks.", None),
    ("VOSS", "Chef on television at 8.30PM", "Ada Voss cooks.", None),
    ("VOSS", "Premier League rower", "Ada Voss rows.", None),
    ("PENIS", "Part of a worm's nickname", "The penis worm.", "crude answer")])
def test_clue_rules(answer, clue, body, rule):
    broken = creator.clue_rule(answer, clue, story(body))
    assert (broken and broken[0]) == rule


@pytest.mark.parametrize("text,found", [
    ("He was killed and she was seriously injured.", ["killed", "seriously injured"]),
    ("They were held captive for a year in confinement.", ["confinement", "held captive"]),
    ("A killer pass, a dead ball, a shot, an attack and a sudden death play-off after an injury.", [])])
def test_severe_words_leave_sports_language_alone(text, found):
    assert creator.severe_words(text) == found


def test_severe_stories_are_removed_before_reading(monkeypatch):
    articles = [{**story("The man was killed there. " + "Filler words here. " * 30), "id": "severe"},
                {**story("A calm day. " + "Filler words here. " * 60 + "Someone was killed."), "id": "fine"}]
    monkeypatch.setattr(creator.news, "get_pool", lambda day: {"articles": articles, "hash": "x"})
    made = creator.Creator("2000-01-01", rates.new_state(), "test")
    assert [a["id"] for a in made.order["sports"]] == ["fine"]  # only the opening text counts
    assert [(x["id"], x["words"]) for x in made.severe] == [("severe", ["killed"])]


@pytest.mark.parametrize("left,works", [(24, True), (16, True), (15, False)])
def test_the_extra_call_needs_sixteen_left(left, works):
    made = creator.Creator.__new__(creator.Creator)
    made.cfg = {"articles_per_topic": 18, "extra_call_articles": 11, "min_candidates": 24, "min_after_extra": 16}
    made.day, made.candidates, made.extra_call = "2000-01-01", [], None
    made.order, made.quality_check, asked = {t: [] for t in creator.MAIN_TOPICS}, lambda c: None, []

    def ask(topic, articles):
        asked.append(topic)
        if len(asked) == 1:
            made.candidates = [{"topic": "sports", "dropped": None}] * left
        return []
    made.ask_for_candidates = ask
    if works:
        made.gather()
    else:
        with pytest.raises(creator.CreationFailed):
            made.gather()
    assert len(asked) == (3 if left >= 24 else 4)
