"""Applies the clue rules to the saved candidates of the five loop days. No model calls.

python -m tests.rules_on_loop
"""
import json
from collections import Counter

import rates
from creator import MAIN_TOPICS, Creator, clue_rule, reading_order
from settings import ROOT

log = json.loads((ROOT / "logs" / "improvement_log.json").read_text(encoding="utf-8"))
for name, item in log["items"].items():
    day = item["news_date"]
    report = json.loads((ROOT / "reports" / "loop" / log["run"] / f"{item['creation']['run_id']}.json").read_text("utf-8"))
    now = Creator(day, rates.new_state(), "rules-on-loop")
    severe = {x["id"]: x["words"] for x in now.severe}
    left, lost_story = [], []
    print(f"\n=== {name} {day}\nDROPPED by the clue rules:")
    for c in (c for c in report["candidates"] if not c["dropped"]):
        if broken := clue_rule(c["answer"], c["clue"], now.articles[c["article"]]):
            print(f"  {c['answer']:<10}{'IN PUZZLE ' if c['in_puzzle'] else ''}{c['clue']}\n            {broken[0]}: {', '.join(broken[1])}")
        else:
            left.append(c)
            if c["article"] in severe:
                lost_story.append(c)
    print(f"LEFT after the clue rules: {len(left)}  {dict(Counter(c['topic'] for c in left))}")
    print("  of these, from stories that are no longer read: "
          + ("; ".join(f"{c['answer']} ({', '.join(severe[c['article']])})" for c in lost_story) or "none"))
    print("KEPT: " + "; ".join(f"{c['answer']}: {c['clue']}" for c in left if c not in lost_story))
    size = now.cfg["articles_per_topic"]
    for t in MAIN_TOPICS:
        before, after = reading_order(now.pool["articles"], t)[:size], now.order[t][:size]
        print(f"{t}: reads {len(after)} articles")
        for a in before:
            if a["id"] in severe:
                print(f"    out: {a['headline']}  <- {', '.join(severe[a['id']])}")
        for a in after:
            if a not in before:
                print(f"    in:  {a['headline']}")
