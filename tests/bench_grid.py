"""How well does grid.py do for different pool sizes? Run: python -m tests.bench_grid

For each size: 20 random pools drawn from the invented test words, 300 attempts per pool.
"""
import random
import time

import grid
from check_puzzle import check
from tests.fixtures import TEST_WORDS, test_puzzle

POOLS, ATTEMPTS = 20, 300

print(f"{POOLS} random pools per size, {ATTEMPTS} attempts per pool\n")
print("pool | pools solved | attempts that worked | avg crossings | best crossings | different layouts | time")
print("size |              |                      | (all layouts) | (avg of pools) | (avg per pool)    | per pool")
examples = []
for size in (12, 16, 24, 40):
    solved = tries = valid = distinct = 0
    crossings, best, start = [], [], time.perf_counter()
    for seed in range(POOLS):
        def score(layout):
            crossings.append(layout.crossings)
            return layout.crossings
        pool = random.Random(seed).sample(TEST_WORDS, size)
        try:
            result = grid.find_best(pool, score=score, seed=seed, attempts=ATTEMPTS, time_limit=10)
        except grid.NoLayoutFound:
            tries += ATTEMPTS
            continue
        assert check(test_puzzle(result.layout)) == []
        solved += 1
        tries, valid, distinct = tries + result.attempts, valid + result.valid, distinct + result.distinct
        best.append(result.score)
        if seed == 0:
            examples.append((size, result))
    seconds = (time.perf_counter() - start) / POOLS
    print(f"{size:4} | {solved:5}/{POOLS}     | {valid / tries:20.1%} | {sum(crossings) / len(crossings):13.2f} | "
          f"{sum(best) / len(best):14.2f} | {distinct / solved:17.1f} | {seconds:.2f}s")

for size, result in examples[-3:]:
    print(f"\nExample from a pool of {size}, seed 0, {result.layout.crossings} crossings, "
          f"checker: {check(test_puzzle(result.layout)) or 'PASS'}")
    print("\n".join("  " + " ".join(row.replace("#", ".")) for row in result.layout.grid))
    print("  " + ", ".join(f"{w['id']} {w['answer']}" for w in result.layout.words))
