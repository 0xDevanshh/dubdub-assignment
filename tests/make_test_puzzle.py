"""Builds tests/test_puzzle.json from the 12 hand-written 9 December clues. TEST FIXTURE ONLY.
Run: python -m tests.make_test_puzzle"""
import json
from pathlib import Path

import grid

HERE = Path(__file__).parent
clues = {c["answer"]: c for c in json.loads((HERE / "player_clues.json").read_text(encoding="utf-8"))["clues"]
         if c["news_date"] == "2026-12-09"}
layout = grid.find_best(clues, seed=0, attempts=5000).layout
words = [{**w, "clue": clues[w["answer"]]["clue"], "topic": clues[w["answer"]]["topic"],
          "source": clues[w["answer"]]["source"]} for w in layout.words]
puzzle = {"puzzle_id": "TEST-FIXTURE", "news_date": "2026-12-09", "grid": list(layout.grid), "words": words}
(HERE / "test_puzzle.json").write_text(json.dumps(puzzle, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("\n".join(" ".join(r) for r in layout.grid))
