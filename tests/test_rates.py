"""All rates here are made up for testing. None come from real plays."""
import itertools
import math

import pytest

import rates


def brute_force(ps):
    total = 0
    for outcome in itertools.product((0, 1), repeat=len(ps)):
        if sum(outcome) in (5, 6):
            total += math.prod(p if won else 1 - p for p, won in zip(ps, outcome))
    return total


@pytest.mark.parametrize("ps", [[0.5] * 8, [0.1, 0.9, 0.35, 0.6, 0.72, 0.2, 0.99, 0.48], [1] * 6 + [0] * 2, [1] * 8,
                                [0] * 8])
def test_chance_matches_brute_force(ps):
    assert rates.chance_of_target(ps) == pytest.approx(brute_force(ps))


def words(*specs):
    return [{"topic": t, "tag": g, "style": s} for t, g, s in specs]


EIGHT = words(("sports", "headline", "direct"), ("sports", "body", "oblique"), ("sports", "body", "medium"),
              ("entertainment", "headline", "medium"), ("entertainment", "body", "direct"),
              ("current_affairs", "headline", "oblique"), ("current_affairs", "body", "medium"),
              ("current_affairs", "headline", "direct"))


def test_score_is_the_product_over_personas_and_matches_brute_force():
    table = rates.new_state()["table"]
    for i, c in enumerate(table.values()):
        c["tried"], c["solved"] = 10 + i, (i * 7) % 10
    expected = 1
    for topic in rates.PERSONA_TOPICS.values():
        expected *= brute_force([rates.solve_rate(table, "own" if w["topic"] == topic else "other", w["tag"], w["style"])
                                 for w in EIGHT])
    assert rates.target_score(table, EIGHT) == pytest.approx(expected)


def test_v0_knows_nothing():
    state = rates.new_state()
    assert state["lessons"] == [] and len(state["table"]) == 12
    assert {rates.solve_rate(state["table"], *key.split("|")) for key in state["table"]} == {0.5}
    assert rates.target_score(state["table"], EIGHT) == pytest.approx(brute_force([0.5] * 8) ** 3)


def test_thin_cells_lean_on_their_group_and_full_cells_do_not():
    table = rates.new_state()["table"]
    table["own|body|direct"] = {"tried": 40, "solved": 40}
    empty_same_group = rates.solve_rate(table, "own", "body", "oblique")
    assert 0.5 < empty_same_group < rates.solve_rate(table, "own", "body", "direct")
    assert rates.solve_rate(table, "own", "headline", "oblique") == 0.5  # another group: untouched
    table["own|body|oblique"] = {"tried": 40, "solved": 0}
    assert rates.solve_rate(table, "own", "body", "oblique") < 0.1      # its own data wins
