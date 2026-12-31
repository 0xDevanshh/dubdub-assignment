"""How the creator learns from one round of play.

Two things change: the solve-rate table (counted by code) and the lessons (proposed by an LLM,
checked by code). The table is always updated, even if the reflection call fails.
"""
import copy
import json
import re

import rates
from llm import LLM, Paused
from player import tokens  # text helper only

MAX_CHANGES, MAX_LESSONS = 2, 6

REFLECTION_PROMPT = """You improve a daily news crossword. Three solvers have just played its latest \
puzzle. The target is that EACH solver solves 5 or 6 of the 8 words. More than 6 means the puzzle was too \
easy for that solver, fewer than 5 means it was too hard.

You get the words (id, answer, clue, topic, clue style, and whether the answer was in a headline that day or \
only in an article's body), what each solver tried in order, and a table of results from all rounds so far. \
Each solver reads one topic in full, called their own topic, and only headlines for the rest. A solver stops \
after too many misses in a row, so later words may never be tried.

A lesson is one general rule for picking answers or writing clues. The creator will follow it on other days, \
with completely different news. Propose at most {max_changes} changes to the lessons:
- add: a new lesson
- revise: better wording for a lesson that did not work as hoped
- retire: remove a lesson that the results speak against
There can be at most {max_lessons} lessons. An empty list is a good answer when the results show no clear pattern.

RULES
- Base each change on what happened, and list the ids of the words that show it.
- Say whether it should make puzzles easier or harder, and what exactly it should affect.
- One sentence of 6 to 35 words, as an instruction. General: never mention a person, place, team, answer or \
event from this puzzle.
- Only about picking answers or writing clues. Never about the solvers, how they are checked, the grid, or \
the creator's fixed rules (word length, sources, accuracy, tragic stories, topic mix).

For each change give: action, lesson_id (for revise and retire, otherwise ""), text ("" for retire), effect, \
affects, evidence, reason. Reply as JSON."""

TEXT = {"type": "string"}


def reply_schema(word_ids, lessons):
    """Only real word ids can be evidence, and only existing lessons can be revised or retired."""
    fields = {"action": {"type": "string", "enum": ["add", "revise", "retire"] if lessons else ["add"]},
              "lesson_id": {"type": "string", "enum": ["", *(x["id"] for x in lessons)]}, "text": TEXT,
              "effect": {"type": "string", "enum": ["easier", "harder"]}, "affects": TEXT,
              "evidence": {"type": "array", "items": {"type": "string", "enum": list(word_ids)}}, "reason": TEXT}
    return {"type": "object", "additionalProperties": False, "required": ["changes"], "properties": {"changes": {
        "type": "array", "items": {"type": "object", "additionalProperties": False, "required": list(fields),
                                   "properties": fields}}}}


# Lessons may not touch the player, the checker or the fixed quality rules.
OFF_LIMITS = re.compile(
    r"\b(the players?|personas?|checker|grids?|9x9|crossings?|prompts?|code|editor|quality (check|rules?)|misses|giv(e|es|ing) up|"
    r"solve rates?|ignore|death|violen\w+|abuse|illness|injur\w+|tragic|first names?|per article|same article|"
    r"\d+ (letters|words)|each topic|topic mix|contain the answer|include the answer)\b", re.I)


# ---------- the table ----------

def cells_for(persona, word):
    match = "own" if word["topic"] == rates.PERSONA_TOPICS[persona] else "other"
    return rates.cell(match, word["tag"], word["style"])


def update_table(table, words, plays):
    """Add one round of results. words: id -> topic, tag, style. A word the persona never
    reached because it gave up is not in its attempts, so it is not counted as evidence."""
    table = copy.deepcopy(table)
    for play in plays:
        for a in play["attempts"]:
            c = table[cells_for(play["persona"], words[a["word"]])]
            c["tried"] += 1
            c["solved"] += a["correct"]
    return table


def table_changes(before, after):
    changes = []
    for key in before:
        if before[key] != after[key]:
            changes.append({"cell": key, "before": before[key], "after": after[key],
                            "rate_before": round(rates.solve_rate(before, *key.split("|")), 3),
                            "rate_after": round(rates.solve_rate(after, *key.split("|")), 3)})
    return changes


# ---------- the reflection call ----------

def reflection_messages(words, plays, table, lessons):
    """words: id -> answer, clue, topic, tag, style. plays: persona, attempts (word, guess, correct,
    rejected), words_solved, gave_up. Player prompts and recalled text are never passed in."""
    lines = ["WORDS"]
    for i, w in words.items():
        lines.append(f"{i} {w['answer']} | {w['topic']} | {w['style']} | {w['tag']} | {w['clue']}")
    for p in plays:
        lines.append(f"\nSOLVER {p['persona']} (own topic: {rates.PERSONA_TOPICS[p['persona']]}): "
                     f"solved {p['words_solved']}, target 5 or 6{', gave up' if p['gave_up'] else ''}")
        for n, a in enumerate(p["attempts"], 1):
            result = "correct" if a["correct"] else f"wrong ({a['guess']})" if a["guess"] else "no answer"
            tried = f"; first tried {a['rejected']}, which does not fit" if a.get("rejected") else ""
            lines.append(f"{n}. {a['word']}: {result}{tried}")
        never = [i for i in words if i not in {a["word"] for a in p["attempts"]}]
        if never:
            lines.append("never tried: " + ", ".join(never))
    lines.append("\nALL ROUNDS SO FAR (solved / tried)")
    lines += [f"{key.replace('|', ', ')}: {c['solved']}/{c['tried']}" for key, c in table.items()]
    lines.append("\nCURRENT LESSONS")
    lines += [f"{x['id']}: {x['text']} (meant to make it {x['effect']}: {x['affects']})" for x in lessons] or ["none"]
    return [{"role": "system", "content": REFLECTION_PROMPT.format(max_changes=MAX_CHANGES, max_lessons=MAX_LESSONS)},
            {"role": "user", "content": "\n".join(lines)}]


# ---------- checking lessons ----------

def names_of_the_day(articles):
    """Words that the day's news only ever writes with a capital letter: people, places, teams."""
    capital, lower = set(), set()
    for a in articles:
        for word in re.findall(r"[^\W\d_]+", a["headline"] + " " + a["body"]):
            (capital if word[0].isupper() else lower).add(word)
    return {t for w in capital for t in tokens(w)} - {t for w in lower for t in tokens(w)}


def word_results(word_ids, plays):
    """id -> (times solved, times missed) over all personas. Words never tried count as neither."""
    tries = [a for p in plays for a in p["attempts"]]
    return {i: (sum(a["correct"] for a in tries if a["word"] == i),
                sum(not a["correct"] for a in tries if a["word"] == i)) for i in word_ids}


def rejection(change, lessons, results, answers, names):
    """Why code refuses a proposed change, or None. results comes from word_results()."""
    ids = {x["id"] for x in lessons}
    if not change["evidence"] or not set(change["evidence"]) <= set(results):
        return "evidence is missing or names unknown words"
    if change["action"] in ("revise", "retire") and change["lesson_id"] not in ids:
        return "there is no such lesson"
    if change["action"] == "retire":
        return None
    if change["action"] == "add" and len(lessons) >= MAX_LESSONS:
        return f"there are already {MAX_LESSONS} lessons"
    if not 6 <= len(change["text"].split()) <= 35:
        return "the lesson is not 6 to 35 words"
    if found := OFF_LIMITS.search(change["text"]):
        return f"it touches something lessons may not change: '{found.group(0)}'"
    said = set(tokens(change["text"] + " " + change["affects"]))
    if found := said & {a.lower() for a in answers}:
        return f"it mentions an answer: {', '.join(sorted(found))}"
    if found := said & names:
        return f"it mentions a name from that day's news: {', '.join(sorted(found))}"
    solved, missed = (sum(results[i][k] for i in set(change["evidence"])) for k in (0, 1))
    if (missed <= solved) if change["effect"] == "easier" else (solved <= missed):
        need = "missed more often than solved" if change["effect"] == "easier" else "solved more often than missed"
        return f"the evidence does not support '{change['effect']}': its words were solved {solved} and missed " \
               f"{missed} times, but must be {need}"
    return None


def apply_changes(state, changes, results, answers, names, round_number):
    """Returns (lessons, accepted, rejected, next lesson number)."""
    lessons, number = copy.deepcopy(state["lessons"]), state["next_lesson"]
    accepted, rejected = [], []
    for i, change in enumerate(changes):
        why = f"only {MAX_CHANGES} changes are allowed per round" if i >= MAX_CHANGES else \
            rejection(change, lessons, results, answers, names)
        if why:
            rejected.append({**change, "why_rejected": why})
            continue
        change = dict(change)
        evidence = [f"round {round_number}: {e}" for e in change["evidence"]]
        if change["action"] == "add":
            change["lesson_id"] = f"L{number}"
            number += 1
            lessons.append({"id": change["lesson_id"], "text": change["text"], "effect": change["effect"],
                            "affects": change["affects"], "evidence": evidence})
        else:
            lesson = next(x for x in lessons if x["id"] == change["lesson_id"])
            change["old_text"] = lesson["text"]
            if change["action"] == "revise":
                lesson.update(text=change["text"], effect=change["effect"], affects=change["affects"],
                              evidence=lesson["evidence"] + evidence)
            else:
                lessons.remove(lesson)
        accepted.append(change)
    return lessons, accepted, rejected, number


# ---------- one round ----------

def learn(state, words, plays, articles, round_number, run_id):
    """Returns (new state, what changed)."""
    table = update_table(state["table"], words, plays)
    reflection = {"status": "ok", "accepted": [], "rejected": []}
    lessons, number = state["lessons"], state["next_lesson"]
    try:
        reply = LLM(run_id).ask_json("reflection", reflection_messages(words, plays, table, lessons),
                                    reply_schema(words, lessons))
        lessons, reflection["accepted"], reflection["rejected"], number = apply_changes(
            state, reply["data"]["changes"], word_results(words, plays), [w["answer"] for w in words.values()],
            names_of_the_day(articles), round_number)
    except Paused:
        raise  # a daily limit: stop here, so that the same command can finish this round later
    except Exception as err:
        reflection["status"] = f"failed: {type(err).__name__}: {err}"
    new = {"version": state["version"] + 1, "lessons": lessons, "next_lesson": number, "table": table}
    return new, {"table": table_changes(state["table"], table), "reflection": reflection}


if __name__ == "__main__":
    print(REFLECTION_PROMPT.format(max_changes=MAX_CHANGES, max_lessons=MAX_LESSONS))
