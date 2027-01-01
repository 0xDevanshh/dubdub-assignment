"""Puts both evaluations in one report: the first 3 days, the new 3 days, and all 6 together.

python combine/evaluations.py      reads the two finished logs, writes logs/evaluation_combined.md

It calls no model and plays nothing. The numbers come from report.py, the same code that wrote each
evaluation. This lives in its own folder because every .py file in the project root is frozen.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import report

FIRST = ["2026-12-21", "2026-12-22", "2026-12-23"]
SECOND = ["2026-12-28", "2026-12-29", "2026-12-30"]
SAME = ("code", "player_hash", "model_digest", "learned_state")


def find(days, logs):
    """The one finished evaluation of exactly these days, current or moved aside by --fresh."""
    paths = [logs / "evaluation.json", *sorted(logs.glob("earlier-*/evaluation.json"))]
    found = [(p, log) for p in paths if p.exists() and (log := json.loads(p.read_text(encoding="utf-8")))["days"] == days]
    if len(found) != 1:
        raise SystemExit(f"expected one evaluation of {', '.join(days)}, found {len(found)}")
    if not found[0][1]["finished"]:
        raise SystemExit(f"the evaluation of {', '.join(days)} has not finished")
    return found[0]


def tables(numbers):
    lines = [f"| Creator | Persona-games on {report.TARGET} | Average distance | Average solved | "
             f"Puzzle plays with all three on {report.TARGET} |", "|---|---|---|---|---|"]
    for name, x in numbers.items():
        a = x["all"]
        lines.append(f"| {name} | {report.share(a['on_target'], a['games'])} | {a['average_distance']} | "
                     f"{a['average_solved']} | {report.share(x['all_three_on_target'], x['plays'])} |")
    for title, part in (("Persona", "personas"), ("Day", "days")):
        lines += ["", f"| Creator | {title} | On target | Average distance | Average solved | Gave up |", "|---|---|---|---|---|---|"]
        for name, x in numbers.items():
            lines += [f"| {name} | {k} | {report.share(a['on_target'], a['games'])} | {a['average_distance']} | "
                      f"{a['average_solved']} | {a['gave_up']} |" for k, a in x[part].items()]
    return lines


def combine(logs, banner=None):
    (path1, one), (path2, two) = find(FIRST, logs), find(SECOND, logs)
    if wrong := [k for k in SAME if one[k] != two[k]]:
        raise SystemExit(f"the two evaluations differ in {', '.join(wrong)}, so they may not be combined")
    lines = ["# Both evaluations", ""] + ([f"**{banner}**", ""] if banner else [])
    lines += ["Written by code. Do not edit.", "",
              "The second evaluation was added after seeing the first result, because 3 days is a small sample. "
              "Code, creators, player and measures are the same in both.", "",
              f"- First: {path1.relative_to(logs)}, finished {one['finished']}",
              f"- Second: {path2.relative_to(logs)}, finished {two['finished']}", f"- Player hash: {one['player_hash']}"]
    for title, items, days in (("First 3 days", one["items"], FIRST), ("New 3 days", two["items"], SECOND),
                               ("All 6 days", {**one["items"], **two["items"]}, FIRST + SECOND)):
        lines += ["", f"## {title}: {', '.join(days)}", "", *tables(report.evaluation_numbers(items)), "",
                  f"{len(days)} puzzles per creator. The repeated games of one puzzle are not independent, so they "
                  "do not make the sample bigger."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = combine(ROOT / "logs")
    (ROOT / "logs" / "evaluation_combined.md").write_text(text, encoding="utf-8")
    print(text)
