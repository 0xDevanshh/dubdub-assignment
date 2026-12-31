"""The commands from start to finish, with FAKE model replies, INVENTED articles and temporary folders.

Nothing here is news or a result. python tests/test_run.py writes tests/example_fake_log.md.
"""
import json
import random
import re
import sys
from pathlib import Path

import jsonschema
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import creator
import learn
import llm
import news
import rates
import report
import run
from check_puzzle import check
from fixtures import TEST_WORDS
from player import PERSONAS
from settings import load_config

LOOP = [f"2001-01-0{n}" for n in range(1, 6)]
EVAL = ["2001-02-01", "2001-02-02"]
FINAL = ["2001-03-01", "2001-03-02", "2001-03-03"]
TOPICS = ("sports", "entertainment", "current_affairs")
LETTERS = "abcdefghijk"
GOOD_LESSON = {"action": "add", "lesson_id": "", "text": "Give every clue one more plain detail from the story",
               "effect": "easier", "affects": "words found in article text", "reason": "FAKE reason"}


def fake_pool(day):
    """INVENTED articles, one test word in each. Half of the words are in headlines."""
    words = list(TEST_WORDS)
    random.Random(day).shuffle(words)
    articles = []
    for n, word in enumerate(words[:54]):
        headline = f"Fake report number {n} about {word.lower()}" if n % 2 else f"Fake report number {n}"
        articles.append({
            "id": f"fake/{day}/{n}", "headline": headline, "topic": TOPICS[n % 3], "section": f"s{n % 4}",
            "tones": ["tone/news"], "word_count": 200, "url": f"https://example.com/{day}/{n}",
            "published_at": f"{day}T10:00:00Z", "published_date": day,
            "body": f"Item {n} was written by Quentin Zorbly. The writer said that {word.lower()} matters in item {n} of day {(LOOP + EVAL + FINAL).index(day)}. " +
                    "All of the fake text here is nothing but filler. " * 15})
    return {"day": day, "hash": "fake", "articles": articles}


class World:
    """Fake versions of everything outside the code: Groq, the local model, the news and git."""

    def __init__(self, monkeypatch, tmp):
        self.root, self.calls, self.games = tmp, [], 0
        self.fail, self.changes, self.stop_at, self.skill = {}, {}, None, 0.6
        cfg = load_config()
        cfg["creator"]["layout_attempts"] = 400
        monkeypatch.setattr(creator, "load_config", lambda: cfg)
        monkeypatch.setattr(run, "load_config", lambda: cfg)
        monkeypatch.setattr(llm, "USAGE_LOG", tmp / "usage.jsonl")
        monkeypatch.setattr(llm, "LLM_DIR", tmp / "llm")
        monkeypatch.setattr(llm.LLM, "_post", lambda *args: self.post(*args))
        monkeypatch.setattr(news, "get_pool", fake_pool)
        monkeypatch.setattr(news, "require_finished_day", lambda day: None)
        monkeypatch.setattr(run, "code_version", lambda: ("FAKE-COMMIT", "fake-code"))
        monkeypatch.setattr(run, "frozen_player", lambda: self)
        monkeypatch.setitem(report.BANNERS, "loop", "FAKE TEST LOG: invented news and fake replies. Not a result.")
        self.cfg, self.hash, self.digest = cfg["player"], "fake-player-hash", "fake-digest"

    def post(self, owner, role, provider, body):
        text = body["messages"][1]["content"]
        self.calls.append((role, body["messages"]))
        if (error := self.fail.get(role)) and error[0] <= sum(r == role for r, _ in self.calls) < error[1]:
            raise error[2]
        if role == "creator":
            data = {"candidates": []}
            for block in re.split(r"\n\n(?=\[)", text)[:18]:
                n = int(block[1:block.index("]")])
                item, word = re.search(r"said that (\w+) matters in item (\d+) of day (\d+)", block).group(2, 1)
                code = "".join(LETTERS[int(x)] for x in (re.search(r"of day (\d+)", block).group(1), *f"{int(item):02}"))
                data["candidates"].append({
                    "answer": word, "clue": f"Fake hint {code} zq", "article": n, "found_in": "text",
                    "sentence": f"The writer said that {word} matters in item {item} of day",
                    "style": rates.STYLES[int(item) % 3]})
        elif role == "quality":
            data = {"items": [{"id": int(i), "reason": "fake", "pass": True} for i in re.findall(r"^id (\d+)", text, re.M)]}
        else:
            n = sum(r == "reflection" for r, _ in self.calls)
            ids = re.findall(r"^(\d+[AD]) ", text, re.M)
            missed = max(ids, key=lambda i: len(re.findall(rf"^\d+\. {i}: (?!correct)", text, re.M)))
            data = {"changes": [{"evidence": [missed], **c} for c in self.changes.get(n, [])]}
        usage = {"prompt_tokens": 1000, "completion_tokens": 500}
        owner._record(role, body["model"], usage)
        return {"model": body["model"], "usage": usage, "choices": [{"message": {"content": json.dumps(data)}}]}, {}

    def ask(self, messages, schema, seed):
        """A FAKE player. It knows a clue's word from the invented pool and is right at random."""
        self.games += 1
        if self.games == self.stop_at:
            raise KeyboardInterrupt
        luck = random.Random(seed)
        open_clues = re.findall(r"^(\w+) \((?:across|down).*Fake hint (\w)(\w)(\w) zq", messages[1]["content"], re.M)
        word_id, *code = luck.choice(open_clues)
        day, tens, ones = (LETTERS.index(x) for x in code)
        body = fake_pool((LOOP + EVAL + FINAL)[day])["articles"][tens * 10 + ones]["body"]
        guess = re.search(r"said that (\w+) matters", body).group(1) if luck.random() < self.skill else ""
        return {"data": {"word": word_id, "guess": guess}, "tokens_in": 1, "tokens_out": 1, "seconds": 0}

    def go(self, kind="loop", days=LOOP, **more):
        return run.execute(kind, days, root=self.root, **more)

    def log(self, name="improvement_log"):
        return json.loads((self.root / "logs" / f"{name}.json").read_text())

    def state(self, n):
        return json.loads((self.root / "state" / f"creator_v{n}.json").read_text())


@pytest.fixture
def world(monkeypatch, tmp_path):
    return World(monkeypatch, tmp_path)


def results(log):
    """What must not depend on stops: puzzles, games and learning, without times."""
    keep = []
    for name, i in log["items"].items():
        games = {k: {x: y for x, y in g.items() if x != "at"} for k, g in i["games"].items()}
        keep.append((name, i["words"], i["predicted"]["personas"], games, i.get("learned")))
    return json.loads(json.dumps(keep))


def test_five_rounds_learn_from_play_and_leave_v0_alone(world):
    world.changes = {1: [GOOD_LESSON]}
    assert world.go() == 0
    assert world.state(0) == rates.new_state()
    assert [world.state(n)["version"] for n in range(6)] == [0, 1, 2, 3, 4, 5]
    log = world.log()
    assert log["finished"] and [i["news_date"] for i in log["items"].values()] == LOOP
    for n, item in enumerate(log["items"].values(), 1):
        before, after = world.state(n - 1), world.state(n)
        assert item["state_version"] == n - 1 and len(item["games"]) == 3
        assert item["predicted"]["at"] <= min(g["at"] for g in item["games"].values())
        tried = lambda s: sum(c["tried"] for c in s["table"].values())
        assert tried(after) - tried(before) == sum(len(g["attempts"]) for g in item["games"].values())
        puzzle = json.loads((world.root / "puzzles" / "loop" / f"round-{n}.json").read_text())
        assert check(puzzle) == []
    # The lesson from round 1 is in every later creator prompt, and in none of round 1's.
    prompts = [m[0]["content"] for role, m in world.calls if role == "creator"]
    assert [GOOD_LESSON["text"] in p for p in prompts] == [False] * 3 + [True] * 12
    text = (world.root / "logs" / "improvement_log.md").read_text()
    assert "FAKE TEST LOG" in text and GOOD_LESSON["text"] in text and "FAKE-COMMIT" in text


@pytest.mark.parametrize("stop_at", [1, 9, 40])
def test_a_stopped_loop_resumes_to_the_same_end(monkeypatch, tmp_path, stop_at):
    folders = [tmp_path / "whole", tmp_path / "stopped"]
    for f in folders:
        f.mkdir()
    with monkeypatch.context() as m:
        whole = World(m, folders[0])
        whole.changes = {2: [GOOD_LESSON]}
        assert whole.go() == 0
    world = World(monkeypatch, folders[1])
    world.changes, world.stop_at = {2: [GOOD_LESSON]}, stop_at
    assert world.go() == 130
    finished = sum(len(i["games"]) for i in world.log()["items"].values())
    assert world.go() == 0
    assert results(world.log()) == results(whole.log())
    assert len(world.calls) == len(whole.calls)  # no model call was made twice
    assert [s["how"] for s in world.log()["sessions"]] == ["stopped by a person", "finished"]
    # Only the unfinished game is played again, never a finished one.
    unfinished = [g for i in results(world.log()) for g in i[3].values()][finished]
    assert world.games - whole.games <= len(unfinished["attempts"]) * 2


def test_a_daily_limit_pauses_and_the_table_is_not_updated_without_reflection(world):
    world.fail["reflection"] = (1, 2, llm.Paused("limit"))
    assert world.go() == 3
    assert not (world.root / "state" / "creator_v1.json").exists()
    assert world.go() == 0


def test_a_failed_reflection_still_updates_the_table(world):
    world.fail["reflection"] = (1, 99, RuntimeError("FAKE outage"))
    assert world.go() == 0
    learned = world.log()["items"]["round-1"]["learned"]
    assert "FAKE outage" in learned["reflection"]["status"] and learned["table"] and world.state(5)["lessons"] == []
    assert "FAKE outage" in (world.root / "logs" / "improvement_log.md").read_text()


def test_failed_creation_is_retried_logged_and_then_fails_loudly(world, capsys):
    world.fail["creator"] = (2, 3, RuntimeError("FAKE error"))
    assert world.go() == 0
    assert [x["new_candidates"] for x in world.log()["items"]["round-1"]["failed_tries"]] == [False]
    world.root, days = world.root / "second", FINAL + EVAL  # other days, so nothing is cached
    world.calls.clear()
    world.fail["creator"] = (1, 999, llm.BudgetReached("FAKE budget"))
    assert world.go(days=days) == 1
    assert "no puzzle after 3 tries" in capsys.readouterr().err
    assert len(world.log()["items"]["round-1"]["failed_tries"]) == 3


def test_evaluate_and_final_use_the_frozen_learned_state(world):
    assert world.go("evaluate", EVAL, only_v0=True) == 0  # early, before the loop
    assert world.go("evaluate", EVAL) == 1                # but no comparison without a learned state
    world.changes = {1: [GOOD_LESSON]}
    assert world.go() == 0
    states = {f.name: f.read_text() for f in (world.root / "state").glob("*.json")}
    before = len(world.calls)
    assert world.go("evaluate", EVAL) == 0
    made = [m[0]["content"] for role, m in world.calls[before:] if role == "creator"]
    assert len(made) == 6 and all(GOOD_LESSON["text"] in p for p in made)  # only "full" called the models
    log = world.log("evaluation")
    assert len(log["items"]) == 6 and all(len(i["games"]) == 9 for i in log["items"].values())
    for day in EVAL:
        v0_run = log["items"][f"v0-{day}"]["creation"]["run_id"]
        assert log["items"][f"table_only-{day}"]["creation"]["candidates_from"] == v0_run
    numbers = report.evaluation_numbers(log["items"])
    assert all(x["all"]["games"] == 18 and x["plays"] == 6 for x in numbers.values())
    assert all([d["games"] for d in x["days"].values()] == [9, 9] and list(x["days"]) == EVAL for x in numbers.values())
    assert f"| full | {EVAL[1]} |" in (world.root / "logs" / "evaluation.md").read_text()
    assert world.go("final", FINAL) == 0
    for n, day in enumerate(FINAL, 1):
        puzzle = json.loads((world.root / "final" / f"final-{n}.json").read_text())
        assert check(puzzle) == [] and puzzle["news_date"] == day and len(puzzle["plays"]) == 3
    assert world.go("final", FINAL) == 1  # never twice
    assert states == {f.name: f.read_text() for f in (world.root / "state").glob("*.json")}


def test_days_may_not_be_mixed(world, capsys):
    assert world.go(days=LOOP[:4]) == 1
    assert world.go(days=LOOP[:4] + ["2026-12-08"]) == 1
    assert world.go("practice", EVAL) == 1
    assert world.go("evaluate", EVAL, only_v0=True) == 0
    assert world.go(days=LOOP[:4] + EVAL[:1]) == 1
    assert "already used for evaluate" in capsys.readouterr().err


def test_the_real_loop_never_reads_practice(world):
    poison = {"version": 5, "lessons": [{"id": "L1", "text": "POISON"}], "next_lesson": 2, "table": "POISON"}
    for folder in ("state/practice", "logs/practice", "puzzles/practice"):
        for name in ("creator_v0", "creator_v5", "improvement_log", "round-1"):
            run.save(world.root / folder / f"{name}.json", {**poison, "days": LOOP, "finished": "POISON"})
    assert world.go("evaluate", EVAL) == 1  # a finished practice loop does not count as a learned state
    assert world.go() == 0
    written = "".join(p.read_text() for p in world.root.rglob("*.json") if "practice" not in p.parts)
    assert "POISON" not in written + json.dumps(world.calls)


def test_fresh_moves_the_earlier_run_aside(world):
    assert world.go() == 0
    first = world.log()["run"]
    assert world.go() == 1 and world.log()["run"] == first
    assert world.go(fresh=True) == 0
    assert (world.root / "logs" / f"earlier-{first}" / "improvement_log.json").exists()
    assert (world.root / "state" / f"earlier-{first}" / "creator_v5.json").exists()


def test_the_run_expects_the_same_player_as_the_frozen_test():
    from test_player_frozen import FROZEN_HASH
    assert run.FROZEN_PLAYER_HASH == FROZEN_HASH


# ---------- learning ----------

WORDS = {i: {"answer": a, "clue": "c", "topic": t, "tag": "body", "style": "direct"}
         for i, a, t in (("1A", "TROPHY", "sports"), ("2D", "ALBUM", "entertainment"), ("3D", "BUDGET", "current_affairs"))}


def game(persona, *tries, gave_up=False):
    return {"persona": persona, "gave_up": gave_up, "words_solved": sum(ok for _, ok in tries),
            "attempts": [{"word": w, "guess": "X", "correct": ok, "rejected": None} for w, ok in tries]}


def test_words_never_attempted_are_not_evidence():
    table = rates.new_state()["table"]
    new = learn.update_table(table, WORDS, [game("sports_fan", ("1A", True), ("2D", False), gave_up=True)])
    assert new["own|body|direct"] == {"tried": 1, "solved": 1}
    assert new["other|body|direct"] == {"tried": 1, "solved": 0}  # 3D was never reached
    assert sum(c["tried"] for c in table.values()) == 0           # the old table is untouched


RESULTS = {i: (0, 3) for i in WORDS}  # every word missed by all three


def change(**more):
    return {**GOOD_LESSON, "evidence": ["1A"], **more}


LESSON = {"id": "L1", "text": "old", "effect": "easier", "affects": "x", "evidence": ["round 1: 1A"]}


@pytest.mark.parametrize("bad, why", [
    (change(evidence=["9A"]), "evidence"), (change(evidence=[]), "evidence"),
    (change(action="revise", lesson_id="L7"), "no such lesson"),
    (change(action="retire", lesson_id="L7"), "no such lesson"),
    (change(text="Too short"), "6 to 35 words"),
    (change(text="Write more clues about stories by Zorbly and friends"), "name"),
    (change(text="Use the word trophy in clues more often now"), "answer"),
    (change(text="Make the player give more guesses before it stops"), "may not change"),
    (change(text="Allow clues about death when the story is big"), "may not change"),
    (change(affects="stories about Zorbly"), "name"),
])
def test_bad_lessons_are_rejected_with_a_reason(bad, why):
    names = learn.names_of_the_day(fake_pool(LOOP[0])["articles"])
    state = {**rates.new_state(), "lessons": [LESSON]}
    lessons, accepted, rejected, _ = learn.apply_changes(state, [bad], RESULTS, ["TROPHY", "ALBUM"], names, 2)
    assert lessons == [LESSON] and not accepted and why in rejected[0]["why_rejected"]


def practice_change(round_number, action):
    """A lesson the reflection model really proposed in the practice loop, with the counts of that round."""
    folder = Path(__file__).resolve().parent.parent / "logs" / "practice"
    item = json.loads((folder / "improvement_log.json").read_text())["items"][f"round-{round_number}"]
    found = next(c for c in item["learned"]["reflection"]["accepted"] if c["action"] == action)
    return found, learn.word_results(item["words"], list(item["games"].values()))


def test_practice_lesson_l1_is_accepted_and_l2_is_rejected():
    l1, results = practice_change(1, "add")
    assert l1["effect"] == "easier" and learn.rejection(l1, [], results, [], set()) is None
    l2, results = practice_change(2, "add")
    assert l2["effect"] == "harder"
    assert "solved 3 and missed 3 times" in learn.rejection(l2, [], results, [], set())


@pytest.mark.parametrize("effect, solved, missed, accepted", [
    ("easier", 1, 2, True), ("easier", 2, 1, False), ("easier", 0, 0, False), ("easier", 1, 1, False),
    ("harder", 2, 1, True), ("harder", 1, 2, False), ("harder", 1, 1, False)])
@pytest.mark.parametrize("action", ["add", "revise"])
def test_a_lesson_needs_results_that_support_it(action, effect, solved, missed, accepted):
    proposal = change(action=action, effect=effect, lesson_id="L1" if action == "revise" else "")
    why = learn.rejection(proposal, [LESSON], {"1A": (solved, missed)}, [], set())
    assert (why is None) == accepted
    assert accepted or f"solved {solved} and missed {missed}" in why


def test_only_real_attempts_count_as_evidence():
    games = [game("sports_fan", ("1A", False), gave_up=True), game("entertainment_fan", ("1A", True), ("2D", False))]
    assert learn.word_results(WORDS, games) == {"1A": (1, 1), "2D": (0, 1), "3D": (0, 0)}


def test_lessons_may_say_solvers_but_not_touch_personas_giving_up_or_the_checker():
    text = "For words that solvers will see only in headlines, use direct clues rather than oblique ones"
    assert learn.rejection(change(text=text), [], RESULTS, [], set()) is None
    for bad in ("Write clues that suit each persona better than now", "Write clues that stop solvers from giving up early",
                "Write clues that the checker will always let through"):
        assert "may not change" in learn.rejection(change(text=bad), [], RESULTS, [], set())


def test_lesson_limits_and_the_three_actions():
    state = {**rates.new_state(), "lessons": [LESSON], "next_lesson": 2}
    lessons, accepted, rejected, number = learn.apply_changes(
        state, [change(action="revise", lesson_id="L1"), change(), change()], RESULTS, [], set(), 2)
    assert [x["id"] for x in lessons] == ["L1", "L2"] and number == 3
    assert lessons[0]["evidence"] == ["round 1: 1A", "round 2: 1A"] and accepted[0]["old_text"] == "old"
    assert "only 2 changes" in rejected[0]["why_rejected"]
    assert learn.apply_changes(state, [change(action="retire", lesson_id="L1")], RESULTS, [], set(), 2)[0] == []
    full = {**state, "lessons": [{**LESSON, "id": f"L{n}"} for n in range(6)]}
    assert "already 6" in learn.apply_changes(full, [change()], RESULTS, [], set(), 2)[2][0]["why_rejected"]
    assert state["lessons"] == [LESSON]


def test_the_reply_format_only_allows_real_ids():
    ok, none, some = change(), learn.reply_schema(WORDS, []), learn.reply_schema(WORDS, [LESSON])
    jsonschema.validate({"changes": [ok]}, none)
    jsonschema.validate({"changes": [change(action="revise", lesson_id="L1")]}, some)
    for bad in (change(evidence=["sports_fan missed 1A"]), change(action="revise", lesson_id="L1")):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate({"changes": [bad]}, none)


def test_reflection_sees_the_play_but_no_prompts_or_reading(world):
    world.changes = {1: [GOOD_LESSON]}
    assert world.go() == 0
    asked = [m[1]["content"] for role, m in world.calls if role == "reflection"]
    assert len(asked) == 5 and all(f"SOLVER {p}" in asked[0] for p in PERSONAS)
    for text in asked:
        assert "Zorbly" not in text and "Headline:" not in text and "You remember" not in text
        assert "https://" not in text and "OPEN CLUES" not in text
    assert GOOD_LESSON["text"] in asked[1]


def test_evaluation_numbers():
    assert [report.distance(n) for n in range(9)] == [5, 4, 3, 2, 1, 0, 0, 1, 2]


if __name__ == "__main__":
    import tempfile
    with pytest.MonkeyPatch.context() as patch, tempfile.TemporaryDirectory() as folder:
        fake = World(patch, Path(folder))
        fake.changes = {1: [GOOD_LESSON], 2: [{**GOOD_LESSON, "text": "Write more clues about stories by Zorbly and friends"}]}
        fake.fail["reflection"] = (3, 4, RuntimeError("FAKE outage"))
        fake.stop_at = 30
        fake.go()
        fake.go()
        text = (Path(folder) / "logs" / "improvement_log.md").read_text()
        (Path(__file__).parent / "example_fake_log.md").write_text(text)
