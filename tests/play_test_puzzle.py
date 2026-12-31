"""All three personas play the hand-made test puzzle, 3 repeats. Run: python -m tests.play_test_puzzle"""
import json
import subprocess
import sys
import time
from pathlib import Path

import news
from player import PERSONAS, TRANSCRIPTS, Player

HERE = Path(__file__).parent
puzzle = json.loads((HERE / "test_puzzle.json").read_text(encoding="utf-8"))
articles = news.get_pool(puzzle["news_date"])["articles"]
answers = {w["id"]: w["answer"] for w in puzzle["words"]}
player = Player()

print("HAND-MADE TEST PUZZLE (not a creator result)")
print("\n".join("  " + " ".join(r).replace("#", ".") for r in puzzle["grid"]))
for w in puzzle["words"]:
    print(f"  {w['id']:<3} {w['answer']:<9} [{w['topic']}] {w['clue']}")

scores, turns = {}, []
for repeat in range(3):
    start = time.time()
    plays = player.play_puzzle(puzzle, articles, repeat)
    path = TRANSCRIPTS / f"{puzzle['puzzle_id']}-r{repeat}.json"
    path.write_text(json.dumps({**puzzle, "plays": plays}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\nREPEAT {repeat} ({time.time() - start:.0f}s wall time)")
    print("  " + subprocess.run([sys.executable, "check_puzzle.py", str(path)], capture_output=True, text=True).stdout.strip())
    for p in plays:
        scores.setdefault(p["persona"], []).append(p["words_solved"])
        shown = [f"{a['word']}:{a['guess'] or '(empty)'}{' ✓' if a['guess'] == answers[a['word']] else ' ✗'}"
                 for a in p["attempts"]]
        print(f"  {p['persona']}: solved {p['words_solved']}, gave_up={p['gave_up']}\n     " + ", ".join(shown))
        turns += json.loads((TRANSCRIPTS / f"{puzzle['puzzle_id']}-{p['persona']}-r{repeat}.json").read_text())["turns"]

print("\nWORDS SOLVED in repeats 0, 1, 2")
for persona in PERSONAS:
    print(f"  {persona:<20} {scores[persona]}")
replies = [t[k] for t in turns for k in ("reply", "second_reply") if k in t]
seconds = sum(r["seconds"] for r in replies)
print(f"\nmodel calls {len(replies)}, {seconds / len(replies):.2f}s each, longest prompt "
      f"{max(r['tokens_in'] for r in replies)} tokens; 'does not fit' retries {sum('second_reply' in t for t in turns)}")
print(f"model time per puzzle (3 personas): {seconds / 3:.0f}s; for 18 evaluation plays: {seconds / 3 * 18 / 60:.1f} minutes")
print(f"model digest {player.digest}\nplayer hash  {player.hash}")
