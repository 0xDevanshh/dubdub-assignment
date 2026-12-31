"""What the creator believes about how often words get solved, and the score built on it.

The table has one cell per (own / other topic) x (headline / body) x (clue style). A cell holds
only counts: how many times such a word was tried, and how many times it was solved.
"""
import math

PERSONA_TOPICS = {"sports_fan": "sports", "entertainment_fan": "entertainment",
                  "current_affairs_fan": "current_affairs"}
MATCHES, TAGS, STYLES = ("own", "other"), ("headline", "body"), ("direct", "medium", "oblique")
TARGET = (5, 6)

# How strongly a cell leans on its group: as if it had already seen this many plays that went the
# way its (own/other, headline/body) group goes. With 4 real plays the two count equally.
GROUP_WEIGHT = 4


def cell(match, tag, style):
    return f"{match}|{tag}|{style}"


def new_state():
    """v0: nothing learned. Every cell is Beta(1,1), which is zero plays plus the flat prior."""
    return {"version": 0, "lessons": [], "next_lesson": 1,
            "table": {cell(m, t, s): {"tried": 0, "solved": 0} for m in MATCHES for t in TAGS for s in STYLES}}


def solve_rate(table, match, tag, style):
    """Posterior mean of the cell, pulled towards the pooled rate of its group."""
    group = [table[cell(match, tag, s)] for s in STYLES]
    pooled = (1 + sum(c["solved"] for c in group)) / (2 + sum(c["tried"] for c in group))
    own = table[cell(match, tag, style)]
    return (1 + own["solved"] + GROUP_WEIGHT * pooled) / (2 + own["tried"] + GROUP_WEIGHT)


def chance_of_target(rates):
    """Probability that the number of solved words is 5 or 6 (Poisson-binomial)."""
    counts = [1.0]
    for p in rates:
        counts = [(counts[k] if k < len(counts) else 0) * (1 - p) + (counts[k - 1] * p if k else 0)
                  for k in range(len(counts) + 1)]
    return sum(counts[k] for k in TARGET)


def persona_chances(table, words):
    """For each persona, the chance of solving 5 or 6. words need topic, tag and style."""
    return {persona: chance_of_target([solve_rate(table, "own" if w["topic"] == topic else "other",
                                                  w["tag"], w["style"]) for w in words])
            for persona, topic in PERSONA_TOPICS.items()}


def predictions(table, words):
    """What the creator expects, per persona, before anyone plays."""
    chances = persona_chances(table, words)
    return {persona: {"expected_solved": round(sum(solve_rate(table, "own" if w["topic"] == topic else "other",
                                                              w["tag"], w["style"]) for w in words), 2),
                      "chance_of_5_or_6": round(chances[persona], 3)}
            for persona, topic in PERSONA_TOPICS.items()}


def target_score(table, words):
    return math.prod(persona_chances(table, words).values())
