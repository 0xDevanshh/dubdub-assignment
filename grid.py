"""Builds 9x9 crossword layouts with exactly 8 connected words. Plain code, no LLM.

How it works: put one random word down, then keep adding random words that legally cross
what is already there. If the grid gets stuck before 8 words, throw it away and restart.
Every layout found is scored, and the best one is returned.
"""
import random
import re
import time
from dataclasses import dataclass

SIZE, WORDS = 9, 8
STEP = {"across": (0, 1), "down": (1, 0)}


class NoLayoutFound(RuntimeError):
    pass


@dataclass(frozen=True)
class Layout:
    grid: tuple       # 9 strings of 9 characters, "#" for empty
    words: tuple      # dicts with id, direction, row, col, answer (row and col count from 1)
    crossings: int    # cells shared by an across word and a down word


@dataclass(frozen=True)
class Result:
    layout: Layout
    score: float
    attempts: int     # random tries made
    valid: int        # tries that reached 8 words
    distinct: int     # different layouts among them
    timed_out: bool   # True means the search was cut short, so the seed may not reproduce it


def count_crossings(layout):
    return layout.crossings


# ---------- placing one word ----------

def fits(cells, word, row, col, direction):
    """Can word start at (row, col), counting from 0? cells maps (row, col) to
    (letter, set of directions using that cell).

    Legal means: inside the grid, empty cells before and after it, every shared cell has the
    same letter and belongs only to a word in the other direction, and every new cell has
    nothing beside it. Any word after the first must cross at least one other word.
    """
    dr, dc = STEP[direction]
    end_row, end_col = row + dr * (len(word) - 1), col + dc * (len(word) - 1)
    if row < 0 or col < 0 or end_row >= SIZE or end_col >= SIZE:
        return False
    if (row - dr, col - dc) in cells or (end_row + dr, end_col + dc) in cells:
        return False
    crossed = False
    for i, letter in enumerate(word):
        r, c = row + dr * i, col + dc * i
        if (r, c) in cells:
            there, directions = cells[r, c]
            if there != letter or direction in directions:
                return False
            crossed = True
        elif (r + dc, c + dr) in cells or (r - dc, c - dr) in cells:
            return False  # touches a neighbour without crossing it
    return crossed or not cells


def place(cells, word, row, col, direction):
    dr, dc = STEP[direction]
    for i, letter in enumerate(word):
        cells.setdefault((row + dr * i, col + dc * i), (letter, set()))[1].add(direction)


def crossing_spots(cells, word):
    """Every legal way to add word to a grid that already has words."""
    spots = set()
    for (r, c), (letter, directions) in cells.items():
        if len(directions) == 2:
            continue
        direction = "down" if "across" in directions else "across"
        dr, dc = STEP[direction]
        for i, mine in enumerate(word):
            if mine == letter and fits(cells, word, r - dr * i, c - dc * i, direction):
                spots.add((r - dr * i, c - dc * i, direction))
    return sorted(spots)  # sorted, so a seed always sees the same order


# ---------- building one layout ----------

def try_once(words, rng):
    """One random attempt. Returns a Layout, or None if it got stuck before 8 words."""
    cells, placed = {}, []
    waiting = rng.sample(words, len(words))
    while len(placed) < WORDS:
        for word in waiting:
            if cells:
                spots = crossing_spots(cells, word)
            else:
                spots = [(r, c, d) for d in STEP for r in range(SIZE) for c in range(SIZE)
                         if fits(cells, word, r, c, d)]
            if spots:
                spot = rng.choice(spots)
                place(cells, word, *spot)
                placed.append((word, *spot))
                waiting.remove(word)
                break
        else:
            return None
        rng.shuffle(waiting)
    return make_layout(cells, placed)


def make_layout(cells, placed):
    """Number the words the standard way: left to right, top to bottom, one number per
    starting cell, shared if an across and a down word both start there."""
    starts = sorted({(r, c) for _, r, c, _ in placed})
    number = {start: n for n, start in enumerate(starts, 1)}
    words = [{"id": f"{number[r, c]}{'A' if d == 'across' else 'D'}", "direction": d,
              "row": r + 1, "col": c + 1, "answer": word}
             for word, r, c, d in sorted(placed, key=lambda p: (p[1], p[2], p[3]))]
    grid = tuple("".join(cells[r, c][0] if (r, c) in cells else "#" for c in range(SIZE))
                 for r in range(SIZE))
    return Layout(grid, tuple(words), sum(len(d) == 2 for _, d in cells.values()))


# ---------- searching ----------

def check_words(words):
    bad = [w for w in words if not re.fullmatch(r"[A-Z]{3,9}", w)]
    if bad:
        raise ValueError(f"answers must be 3 to 9 letters, A-Z only: {bad}")
    repeated = sorted({w for w in words if words.count(w) > 1})
    if repeated:
        raise ValueError(f"duplicate words: {repeated}")
    if len(words) < WORDS:
        raise ValueError(f"need at least {WORDS} candidate words, got {len(words)}")


def find_best(words, score=count_crossings, seed=0, attempts=1000, time_limit=30.0):
    """Best-scoring layout from a fixed number of random attempts.

    score(layout) returns a number, or anything else that can be compared; higher is better.
    It may return None to refuse a layout.
    The search stops on the attempt count, not the clock, so the same words, seed and
    attempts always give the same answer on any computer. If no attempt has worked by then,
    it keeps trying until time_limit seconds, then raises NoLayoutFound.
    """
    words = list(words)
    check_words(words)
    rng, start = random.Random(seed), time.monotonic()
    best, best_score, seen, tries, valid, timed_out = None, None, set(), 0, 0, False
    while tries < attempts or best is None:
        if time.monotonic() - start > time_limit:
            timed_out = True
            break
        tries += 1
        layout = try_once(words, rng)
        if layout is None:
            continue
        valid += 1
        if layout.grid in seen:
            continue
        seen.add(layout.grid)
        value = score(layout)
        if value is not None and (best is None or value > best_score):
            best, best_score = layout, value
    if best is None:
        raise NoLayoutFound(f"no valid {WORDS}-word layout from {len(words)} candidates "
                            f"after {tries} attempts in {time_limit:g}s")
    return Result(best, best_score, tries, valid, len(seen), timed_out)
