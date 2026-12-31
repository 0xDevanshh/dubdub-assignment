import random
import time

import pytest

import grid
from check_puzzle import check
from tests.fixtures import TEST_WORDS, test_puzzle


def cells_with(*placements):
    cells = {}
    for p in placements:
        assert grid.fits(cells, *p), p
        grid.place(cells, *p)
    return cells


def errors_for(*placements):
    """What the real checker says about a layout built without using fits()."""
    cells = {}
    for p in placements:
        grid.place(cells, *p)
    return check(test_puzzle(grid.make_layout(cells, list(placements))))


def test_100_grids_pass_the_real_checker():
    seen = set()
    for seed in range(100):
        pool = random.Random(seed).sample(TEST_WORDS, 20)
        layout = grid.find_best(pool, seed=seed, attempts=20).layout
        assert check(test_puzzle(layout)) == []
        assert {w["answer"] for w in layout.words} <= set(pool)
        seen.add(layout.grid)
    assert len(seen) == 100


@pytest.mark.parametrize("word,row,col,direction,why", [
    ("GOAL", 5, 3, "across", "side by side with ALBUM"),
    ("GOAL", 4, 7, "across", "starts right after ALBUM ends"),
    ("GOAL", 5, 2, "down", "starts directly below ALBUM"),
    ("BANK", 4, 4, "across", "lies on top of ALBUM in the same direction"),
    ("ROBOT", 3, 2, "down", "crosses on a different letter"),
])
def test_bad_adjacency_is_refused(word, row, col, direction, why):
    cells = cells_with(("ALBUM", 4, 2, "across"))
    assert not grid.fits(cells, word, row, col, direction), why


def test_checker_agrees_that_touching_words_are_wrong():
    errors = errors_for(("ALBUM", 4, 2, "across"), ("GOAL", 5, 3, "across"))
    assert any("words has None" in e for e in errors)


def test_disconnected_word_is_refused():
    assert not grid.fits(cells_with(("ALBUM", 0, 0, "across")), "GOAL", 8, 0, "across")
    assert "words are not all connected" in errors_for(("ALBUM", 0, 0, "across"), ("GOAL", 8, 0, "across"))


@pytest.mark.parametrize("row,col,direction", [
    (0, 5, "across"), (5, 0, "down"), (-1, 0, "down"), (0, -1, "across"), (0, 9, "down")])
def test_word_running_off_the_grid_is_refused(row, col, direction):
    assert not grid.fits({}, "ALBUM", row, col, direction)


def test_word_touching_the_edge_is_allowed():
    assert grid.fits({}, "ALBUM", 0, 4, "across") and grid.fits({}, "ALBUM", 4, 8, "down")


def test_one_cell_can_start_an_across_and_a_down_word():
    placed = [("COACH", 0, 0, "across"), ("COURT", 0, 0, "down")]
    layout = grid.make_layout(cells_with(*placed), placed)
    assert [(w["id"], w["row"], w["col"]) for w in layout.words] == [("1A", 1, 1), ("1D", 1, 1)]
    errors = check(test_puzzle(layout))
    assert errors == ["need exactly 8 words with unique ids"]  # only 2 words, ids are right


def test_bad_candidate_lists_are_refused():
    with pytest.raises(ValueError, match="duplicate words: .*GOAL"):
        grid.find_best(TEST_WORDS[:10] + ["GOAL", "GOAL"])
    with pytest.raises(ValueError, match="need at least 8"):
        grid.find_best(TEST_WORDS[:7])
    for bad in ("TV", "goal", "TEN GOALS", "ABCDEFGHIJ"):
        with pytest.raises(ValueError, match="3 to 9 letters"):
            grid.find_best(TEST_WORDS[:10] + [bad])


def test_same_seed_same_grid():
    runs = [grid.find_best(TEST_WORDS[:20], seed=s, attempts=50) for s in (7, 7, 8)]
    assert runs[0] == runs[1]
    assert runs[0].layout != runs[2].layout


def test_scoring_function_decides_the_winner():
    def few_letters(layout):
        return -sum(len(w["answer"]) for w in layout.words)
    pool = TEST_WORDS[:20]
    short = grid.find_best(pool, score=few_letters, seed=1, attempts=200)
    crossed = grid.find_best(pool, seed=1, attempts=200)
    assert short.score >= few_letters(crossed.layout) and crossed.score >= short.layout.crossings
    assert short.layout != crossed.layout


def test_impossible_words_fail_clearly_within_the_time_limit():
    no_shared_letters = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG", "HHH"]
    start = time.monotonic()
    with pytest.raises(grid.NoLayoutFound, match="no valid 8-word layout from 8 candidates"):
        grid.find_best(no_shared_letters, time_limit=0.3)
    assert time.monotonic() - start < 2
