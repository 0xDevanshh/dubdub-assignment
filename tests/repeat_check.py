"""Does the same game come out the same when the model really runs again?
Run after play_test_puzzle: python -m tests.repeat_check"""
import json
import tempfile
from pathlib import Path

import news
import ollama
from player import TRANSCRIPTS, Player, Reading, play

puzzle = json.loads((Path(__file__).parent / "test_puzzle.json").read_text(encoding="utf-8"))
articles = news.get_pool(puzzle["news_date"])["articles"]
player = Player()
with tempfile.TemporaryDirectory() as empty:
    ollama.REPLY_DIR = Path(empty)  # an empty cache, so every call goes to the model
    for persona in ("sports_fan", "current_affairs_fan"):
        again, transcript = play(persona, puzzle["words"], puzzle["news_date"],
                                 Reading(persona, articles, player.cfg), player.ask, 0)
        saved = json.loads((TRANSCRIPTS / f"{puzzle['puzzle_id']}-{persona}-r0.json").read_text(encoding="utf-8"))
        assert not any(t["reply"]["from_cache"] for t in transcript["turns"])
        print(f"{persona}: {len(transcript['turns'])} fresh turns, identical to the saved game: {again == saved['play']}")
