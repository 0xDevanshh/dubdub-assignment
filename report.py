"""Turns a run's log into readable Markdown, and works out the evaluation numbers."""
import rates

BANNERS = {"practice": "PRACTICE RUN on development days. This is not a result and the real loop never reads it."}
TARGET = "5 or 6"


def on_target(solved):
    return solved in rates.TARGET


def distance(solved):
    """Words away from the nearest end of 5-6."""
    return max(min(rates.TARGET) - solved, solved - max(rates.TARGET), 0)


def summary(games):
    """games: list of games, any persona."""
    n = len(games)
    return {"games": n, "on_target": sum(on_target(g["words_solved"]) for g in games),
            "average_distance": round(sum(distance(g["words_solved"]) for g in games) / n, 2) if n else None,
            "average_solved": round(sum(g["words_solved"] for g in games) / n, 2) if n else None,
            "gave_up": sum(g["gave_up"] for g in games)}


def evaluation_numbers(items):
    """Per creator: all games, each persona, and puzzle plays where EACH persona was on target."""
    result = {}
    for creator in dict.fromkeys(i["creator"] for i in items.values()):
        mine = [i for i in items.values() if i["creator"] == creator]
        games = [g for i in mine for g in i["games"].values()]
        plays = [[i["games"].get(f"{p}|{r}") for p in rates.PERSONA_TOPICS]
                 for i in mine for r in sorted({k.split("|")[1] for k in i["games"]})]
        plays = [p for p in plays if all(p)]
        result[creator] = {"all": summary(games), "plays": len(plays),
                           "all_three_on_target": sum(all(on_target(g["words_solved"]) for g in p) for p in plays),
                           "personas": {p: summary([g for g in games if g["persona"] == p])
                                        for p in rates.PERSONA_TOPICS},
                           "days": {i["news_date"]: summary(list(i["games"].values())) for i in mine}}
    return result


def share(part, whole):
    return f"{part} of {whole} ({part / whole:.0%})" if whole else "none yet"


def describe_attempts(game):
    parts = []
    for a in game["attempts"]:
        text = a["guess"] or "no answer"
        if a["rejected"]:
            text = f"{a['rejected']} did not fit, then {text}"
        parts.append(f"{a['word']} {text} {'✓' if a['correct'] else '✗'}")
    return ", ".join(parts)


def puzzle_lines(item):
    lines = []
    for x in item["failed_tries"]:
        lines.append(f"- Failed try at {x['at']}: {x['error']}")
    if not item["puzzle"]:
        return [*lines, "- No puzzle yet."]
    lines += ["", "| Word | Answer | Clue | Topic | Style | Found in |", "|---|---|---|---|---|---|"]
    for i, w in item["words"].items():
        lines.append(f"| {i} | {w['answer']} | {w['clue'].replace('|', '/')} | {w['topic']} | {w['style']} | {w['tag']} |")
    lines += ["", f"Predicted at {item['predicted']['at']}, before any game:", "",
              f"| Persona | Predicted words | Chance of {TARGET} | Real words | On target | Gave up |",
              "|---|---|---|---|---|---|"]
    repeats = sorted({k.split("|")[1] for k in item["games"]}) or ["0"]
    for persona, p in item["predicted"]["personas"].items():
        games = [g for r in repeats if (g := item["games"].get(f"{persona}|{r}"))]
        lines.append(f"| {persona} | {p['expected_solved']} | {p['chance_of_5_or_6']:.0%} | "
                     f"{', '.join(str(g['words_solved']) for g in games) or 'not played'} | "
                     f"{', '.join('yes' if on_target(g['words_solved']) else 'no' for g in games)} | "
                     f"{', '.join('yes' if g['gave_up'] else 'no' for g in games)} |")
    if item["games"]:
        lines += ["", "Attempts in order:", ""]
        lines += [f"- {g['persona']}{f' (game {int(k[-1]) + 1})' if len(repeats) > 1 else ''}: {describe_attempts(g)}"
                  for k, g in item["games"].items()]
    if item["tokens"].get("qwen/qwen3.8-27b") == 0 and item["creation"].get("run_id"):
        lines += ["", "The candidates came from the cache: an earlier run had asked for exactly the same thing."]
    if source := item["creation"].get("candidates_from"):
        lines += ["", f"The candidates are those of {source}."]
    lines += ["", "Tokens: " + (", ".join(f"{m} {n}" for m, n in item["tokens"].items()) or "none")
              + ". Working time: " + ", ".join(f"{k} {v:.0f}s" for k, v in item["seconds"].items())
              + f". Checker: {item.get('checker', 'not run yet')}."]
    return lines


def lesson_line(c):
    old = f" (was: \"{c['old_text']}\")" if c.get("old_text") else ""
    return (f"{c['action']} {c['lesson_id']}: \"{c['text']}\"{old} | should be {c['effect']}: {c['affects']} | "
            f"evidence: {', '.join(c['evidence'])} | {c['reason']}")


def learned_lines(learned):
    lines = [f"State v{learned['state_before']} → v{learned['state_after']}", "", "Solve-rate table changes:", "",
             "| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |", "|---|---|---|---|---|"]
    for c in learned["table"]:
        b, a = c["before"], c["after"]
        lines.append(f"| {c['cell'].replace('|', ', ')} | {b['solved']}/{b['tried']} | {a['solved']}/{a['tried']} | "
                     f"{c['rate_before']:.0%} | {c['rate_after']:.0%} |")
    r = learned["reflection"]
    lines += ["", f"Reflection: {r['status']}", ""]
    lines += [f"- Accepted: {lesson_line(c)}" for c in r["accepted"]] or ["- No lesson was changed."]
    lines += [f"- Rejected by code ({c['why_rejected']}): {lesson_line(c)}" for c in r["rejected"]]
    lines += ["", "Lessons now:", ""]
    lines += [f"- {x['id']} ({x['effect']}): {x['text']} [{'; '.join(x['evidence'])}]" for x in learned["lessons"]] or ["- none"]
    return lines


def render(log):
    title = {"loop": "Improvement log", "practice": "Improvement log (PRACTICE)", "evaluate": "Evaluation",
             "final": "Final run"}[log["kind"]]
    lines = [f"# {title}", ""]
    if banner := log.get("banner") or BANNERS.get(log["kind"]):
        lines += [f"**{banner}**", ""]
    lines += ["Written by code. Do not edit.", "", f"- Days: {', '.join(log['days'])}", f"- Commit: {log['commit']}",
              f"- Player hash: {log['player_hash']}", f"- Finished: {log['finished'] or 'not yet'}"]
    lines += [f"- Session {n}: {s['started']} to {s['ended'] or '?'}, {s['how']}" for n, s in enumerate(log["sessions"], 1)]
    lines += ["", "Predicted words are the learned solve rates added up. They do not allow for giving up early."]
    if log["kind"] == "evaluate" and any(i["games"] for i in log["items"].values()):
        lines += ["", "## Result", "", f"| Creator | Persona-games on {TARGET} | Average distance | Average solved | "
                  f"Puzzle plays with all three on {TARGET} |", "|---|---|---|---|---|"]
        numbers = evaluation_numbers(log["items"])
        for name, x in numbers.items():
            a = x["all"]
            lines.append(f"| {name} | {share(a['on_target'], a['games'])} | {a['average_distance']} | {a['average_solved']} | "
                         f"{share(x['all_three_on_target'], x['plays'])} |")
        lines += ["", "| Creator | Persona | On target | Average distance | Average solved | Gave up |", "|---|---|---|---|---|---|"]
        for name, x in numbers.items():
            for persona, a in x["personas"].items():
                lines.append(f"| {name} | {persona} | {share(a['on_target'], a['games'])} | {a['average_distance']} | "
                             f"{a['average_solved']} | {a['gave_up']} |")
        lines += ["", "| Creator | Day | On target | Average distance | Average solved | Gave up |", "|---|---|---|---|---|---|"]
        for name, x in numbers.items():
            for day, a in x["days"].items():
                lines.append(f"| {name} | {day} | {share(a['on_target'], a['games'])} | {a['average_distance']} | "
                             f"{a['average_solved']} | {a['gave_up']} |")
        lines += ["", f"There are only {len(log['days'])} puzzles per creator. The repeated games of one puzzle are "
                  "not independent, so they do not make the sample bigger."]
    for name, item in log["items"].items():
        lines += ["", f"## {name}: news of {item['news_date']}"
                  + (f", creator v{item['state_version']}" if item["puzzle"] else ""), "", *puzzle_lines(item)]
        if item.get("learned"):
            lines += ["", *learned_lines(item["learned"])]
    return "\n".join(lines) + "\n"
