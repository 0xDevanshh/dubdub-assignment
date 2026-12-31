"""Player rules, tested with a scripted model. No Ollama needed; all news here is invented."""
import json

import pytest

import grid
import ollama
import player
from check_puzzle import check
from player import PERSONAS, Board, Reading, play
from tests.fixtures import TEST_WORDS, test_puzzle

CFG = {"passage_words": 80, "headlines_per_clue": 3, "passages_per_clue": 2}
LAYOUT = grid.find_best(TEST_WORDS[:24], seed=1, attempts=100).layout
WORDS = [{**w, "clue": f"Clue number {i}"} for i, w in enumerate(LAYOUT.words)]
ANSWERS = {w["id"]: w["answer"] for w in WORDS}


def article(topic, headline, body):
    return {"id": headline, "topic": topic, "headline": headline, "body": body, "section": "x",
            "url": "https://example.com/" + headline.replace(" ", "-"), "published_date": "2000-01-01"}


ARTICLES = [article("sports", "Rowers win regatta", "The sportsbody crew rowed on the lake."),
            article("entertainment", "Painter opens show", "The entertainmentbody canvas hung in a hall."),
            article("current_affairs", "Council passes plan", "The affairsbody vote passed at night."),
            article("other", "Soup recipe shared", "The otherbody soup needs salt.")]


def scripted(results):
    """A fake model: takes open words in order; True answers correctly, False wrongly, None passes."""
    results = iter(results)

    def ask(messages, schema, seed):
        word_id = schema["properties"]["word"]["enum"][0]
        outcome = next(results)
        if outcome is None:
            guess = ""
        else:
            guess = ANSWERS[word_id] if outcome else wrong(messages, word_id)
        return {"data": {"word": word_id, "guess": guess}}
    return ask


def wrong(messages, word_id):
    """A wrong guess that still fits the visible letters."""
    line = next(x for x in messages[1]["content"].splitlines() if x.startswith(word_id + " ("))
    pattern = line.split("letters, ")[1].split(")")[0]
    return pattern.replace("_", "Z")


def game(persona, results):
    return play(persona, WORDS, "2000-01-01", Reading(persona, ARTICLES, CFG), scripted(results))


def passes_checker(result):
    puzzle = test_puzzle(LAYOUT)
    puzzle["plays"] = [result if p["persona"] == result["persona"] else p for p in puzzle["plays"]]
    return check(puzzle) == []


# ---------- misses, giving up, scoring ----------

@pytest.mark.parametrize("persona,limit", [("sports_fan", 3), ("entertainment_fan", 4), ("current_affairs_fan", 6)])
def test_gives_up_at_the_limit(persona, limit):
    result, _ = game(persona, [None] * 8)
    assert len(result["attempts"]) == limit and result["gave_up"] and result["words_solved"] == 0
    assert passes_checker(result)


@pytest.mark.parametrize("persona,results,attempts,gave_up,solved", [
    ("sports_fan", [False, None, True, False, None, True, True, True], 8, False, 4),  # reset by a right answer
    ("sports_fan", [True] * 5 + [False] * 3, 8, True, 5),                             # gives up on the last word
    ("entertainment_fan", [True] * 5 + [False] * 3, 8, False, 5),                     # same game, higher limit
    ("entertainment_fan", [True] * 2 + [False, None] * 2, 6, True, 2),
    ("current_affairs_fan", [True] * 2 + [False] * 6, 8, True, 2),
    ("current_affairs_fan", [False] * 5 + [True] * 3, 8, False, 3),
    ("sports_fan", [True] * 8, 8, False, 8)])
def test_scoring_agrees_with_the_real_checker(persona, results, attempts, gave_up, solved):
    result, _ = game(persona, results)
    assert (len(result["attempts"]), result["gave_up"], result["words_solved"]) == (attempts, gave_up, solved)
    assert passes_checker(result)


def test_only_correct_words_reveal_letters_and_each_word_gets_one_try():
    board = Board(WORDS, 3)
    first, second = WORDS[0]["id"], WORDS[1]["id"]
    board.attempt(first, "Z" * len(ANSWERS[first]))
    assert board.letters == {}
    board.attempt(second, ANSWERS[second])
    assert sorted(board.letters.values()) == sorted(ANSWERS[second])
    assert {c["id"] for c in board.open_clues()} == set(ANSWERS) - {first, second}
    crossed = [c for c in board.open_clues() if c["pattern"].strip("_")]
    assert crossed and all(player.fits(ANSWERS[c["id"]], c["pattern"]) for c in crossed)


# ---------- the "does not fit" second chance ----------

def test_a_guess_that_cannot_fit_gets_one_correction():
    word_id, answer = WORDS[0]["id"], WORDS[0]["answer"]
    replies = iter(["TOOLONGTOFITANYWHERE", answer])
    seen = []

    def ask(messages, schema, seed):
        seen.append((messages, schema["properties"]["word"]["enum"], seed))
        return {"data": {"word": word_id, "guess": next(replies)}}
    clues = Board(WORDS, 3).open_clues()
    turn = player.take_turn("sports_fan", clues, {c["id"]: player.NOTHING for c in clues}, ask, lambda retry: retry)
    assert (turn["rejected_guess"], turn["guess"]) == ("TOOLONGTOFITANYWHERE", answer)
    assert "does not fit" in seen[1][0][-1]["content"] and seen[1][1] == [word_id]
    assert len(seen) == 2 and seen[0][2] != seen[1][2]


def test_a_wrong_guess_that_fits_and_an_empty_guess_get_no_second_chance():
    for outcome in (False, None):
        _, transcript = game("sports_fan", [outcome, True, True, True, True, True, True, True])
        assert "rejected_guess" not in transcript["turns"][0]


# ---------- nothing secret reaches the prompt ----------

def test_secrets_never_reach_a_prompt():
    secret_words = [{**w, "topic": "SECRETTOPIC", "tag": "SECRETTAG", "creator_state": "SECRETSTATE",
                     "source": {"url": "https://secret.example/x", "title": "SECRETTITLE"}} for w in WORDS]
    for persona in PERSONAS:
        # Wrong guesses only, so no answer may legitimately show up as solved letters.
        _, transcript = play(persona, secret_words, "2000-01-01", Reading(persona, ARTICLES, CFG),
                             scripted([None] * 8))
        prompts = json.dumps([t["messages"] for t in transcript["turns"]])
        assert "secret" not in prompts.lower() and "http" not in prompts
        for answer in ANSWERS.values():
            assert answer.lower() not in prompts.lower()


def test_an_answer_may_appear_only_through_permitted_reading():
    news_story = [article("sports", "Rowers win", "At the lake clue number ZEBRA won.")]
    clue = "Clue number at the lake"
    assert "ZEBRA" in str(Reading("sports_fan", news_story, CFG).recall(clue))
    assert "ZEBRA" not in str(Reading("entertainment_fan", news_story, CFG).recall(clue))


def test_board_does_not_expose_answers():
    for clue in Board(WORDS, 3).open_clues():
        assert set(clue) == {"id", "direction", "clue", "length", "pattern"}
        assert set(clue["pattern"]) == {"_"}


# ---------- reading ----------

@pytest.mark.parametrize("persona,own", [("sports_fan", "sportsbody"), ("entertainment_fan", "entertainmentbody"),
                                         ("current_affairs_fan", "affairsbody")])
def test_permitted_reading(persona, own):
    reading = Reading(persona, ARTICLES, CFG)
    assert reading.headlines == [a["headline"] for a in ARTICLES]  # every headline of the day
    text = " ".join(reading.passages)
    assert own in text
    for other in {"sportsbody", "entertainmentbody", "affairsbody", "otherbody"} - {own}:
        assert other not in text


def test_passages_keep_every_word():
    body = " ".join(f"word{i}" + ("." if i % 17 == 0 else "") for i in range(500))
    parts = player.split_passages(body, 80)
    assert " ".join(parts) == body and max(len(p.split()) for p in parts) <= 80


def test_nothing_carries_over_between_games():
    first = game("sports_fan", [True] * 8)
    game("entertainment_fan", [False] * 4)
    assert game("sports_fan", [True] * 8) == first


# ---------- reproducibility and identity ----------

def test_seed_depends_only_on_the_game_position():
    base = ("2000-01-01", "sports_fan", 1, 0, 0)
    assert player.call_seed(*base) == player.call_seed(*base)
    changed = [("2000-01-02", "sports_fan", 1, 0, 0), ("2000-01-01", "entertainment_fan", 1, 0, 0),
               ("2000-01-01", "sports_fan", 2, 0, 0), ("2000-01-01", "sports_fan", 1, 1, 0)]
    assert len({player.call_seed(*c) for c in [base, *changed]}) == 5


def test_hash_changes_with_model_settings_or_prompt():
    cfg = {"model": "m", "temperature": 0.2}
    base = player.player_hash(cfg, "digest", "prompt")
    assert base == player.player_hash(dict(cfg), "digest", "prompt")
    assert len({base, player.player_hash({**cfg, "model": "n"}, "digest", "prompt"),
                player.player_hash({**cfg, "temperature": 0.3}, "digest", "prompt"),
                player.player_hash(cfg, "other", "prompt"),
                player.player_hash(cfg, "digest", "new prompt")}) == 5


def test_a_prompt_that_fills_the_context_is_refused(monkeypatch, tmp_path):
    class Full:
        status_code = 200

        def json(self):
            return {"prompt_eval_count": 95, "eval_count": 5, "done_reason": "stop", "total_duration": 1,
                    "message": {"content": "{}"}}
    monkeypatch.setattr(ollama, "REPLY_DIR", tmp_path)
    monkeypatch.setattr(ollama.requests, "post", lambda *a, **k: Full())
    cfg = {"base_url": "http://x", "model": "m", "think": False, "temperature": 0, "num_ctx": 100, "num_predict": 10}
    with pytest.raises(RuntimeError, match="may have been cut off"):
        ollama.chat_json(cfg, "d", [], {}, 1)
