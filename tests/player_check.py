"""Do the three personas behave like different readers? Run: python -m tests.player_check

Every persona gets every hand-written clue alone, with no crossing letters, once with its reading
and once with no reading at all. The results describe the player only; the creator never sees them.
"""
import json
from pathlib import Path

import news
from player import NOTHING, PERSONAS, Board, Player, Reading, call_seed, take_turn, tokens

CLUES = json.loads((Path(__file__).parent / "player_clues.json").read_text(encoding="utf-8"))["clues"]
GROUPS = [("own topic", "headline"), ("own topic", "body"), ("other topic", "headline"), ("other topic", "body")]


def run(player):
    pools = {d: news.get_pool(d)["articles"] for d in {c["news_date"] for c in CLUES}}
    rows = []
    for persona, info in PERSONAS.items():
        readings = {d: Reading(persona, pools[d], player.cfg) for d in pools}
        for c in CLUES:
            word = {"id": "1A", "direction": "across", "row": 1, "col": 1, "answer": c["answer"], "clue": c["clue"]}
            open_clues = Board([word], info["limit"]).open_clues()
            recalled = readings[c["news_date"]].recall(c["clue"])
            row = {"persona": persona, "answer": c["answer"], "topic": c["topic"], "where": c["where"],
                   "own": "own topic" if c["topic"] == info["topic"] else "other topic",
                   "recalled": c["answer"].lower() in tokens(" ".join(recalled["headlines"] + recalled["passages"]))}
            for name, memory in (("reading", recalled), ("control", NOTHING)):
                turn = take_turn(persona, open_clues, {"1A": memory}, player.ask,
                                 lambda retry: call_seed(c["news_date"], persona, f"clue-{c['n']}-{name}", 0, retry))
                row[name] = turn["guess"]
                row[name + "_solved"] = turn["guess"] == c["answer"]
            rows.append(row)
    return rows


def share(rows, field):
    hits = sum(r[field] for r in rows)
    return f"{hits}/{len(rows)} ({hits / len(rows):.0%})"


def show(rows):
    print(f"{'group':<24}{'solved':>14}{'answer recalled':>18}{'control, no reading':>22}")
    for own, where in GROUPS:
        g = [r for r in rows if (r["own"], r["where"]) == (own, where)]
        print(f"{own + ' + ' + where:<24}{share(g, 'reading_solved'):>14}{share(g, 'recalled'):>18}"
              f"{share(g, 'control_solved'):>22}")


if __name__ == "__main__":
    rows = run(Player())
    show(rows)
    for persona in PERSONAS:
        print(f"\n{persona}")
        show([r for r in rows if r["persona"] == persona])
    print("\nOwn-topic failures:")
    for r in rows:
        if r["own"] == "own topic" and not r["reading_solved"]:
            why = "model missed it in the recalled text" if r["recalled"] else "recall did not find it"
            print(f"  {r['persona']}, {r['where']}, {r['answer']}: guessed {r['reading'] or '(empty)'} - {why}")
    print("\nOther topic + body solves (the persona could not have read these):")
    for r in rows:
        if (r["own"], r["where"]) == ("other topic", "body") and r["reading_solved"]:
            print(f"  {r['persona']}, {r['answer']}: control {'also solved it' if r['control_solved'] else 'did not solve it'}"
                  f", answer in recalled text: {r['recalled']}")
