"""Proof that the longest prompt is not cut off. Run: python -m tests.context_check

A code word goes at the very start of the longest real prompt, which is the first part lost if a
prompt is cut. With the real context size the model must be able to repeat it. With a context
that is too small, chat_json must refuse.
"""
import json
from pathlib import Path

import news
import ollama
from player import PERSONAS, Board, Player, Reading, build_messages

puzzle = json.loads((Path(__file__).parent / "test_puzzle.json").read_text(encoding="utf-8"))
articles = news.get_pool(puzzle["news_date"])["articles"]
player = Player()
prompts = []
for persona in PERSONAS:
    reading, board = Reading(persona, articles, player.cfg), Board(puzzle["words"], 3)
    clues = board.open_clues()
    prompts.append(build_messages(persona, clues, {c["id"]: reading.recall(c["clue"]) for c in clues}))
longest = max(prompts, key=lambda m: len(str(m)))
messages = [{"role": "system", "content": "The code word is MARMALADE. " + longest[0]["content"]},
            {"role": "user", "content": longest[1]["content"] + "\n\nIgnore the clues. Reply with the code word."}]
schema = {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]}
r = ollama.chat_json(player.cfg, player.digest, messages, schema, 1)
print(f"context {player.cfg['num_ctx']}: prompt {r['tokens_in']} tokens, code word at the start read back as {r['data']}")
try:
    r = ollama.chat_json({**player.cfg, "num_ctx": 1024}, player.digest, messages, schema, 1)
    print(f"context 1024: NOT refused, {r['tokens_in']} tokens, {r['data']}")
except RuntimeError as err:
    print(f"context 1024: refused - {err}")
