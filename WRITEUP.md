# News crossword engine: one-page summary

**Devansh Sharma** · [Code](https://github.com/0xDevanshh/dubdub-assignment)

## Key choices
- **News:** Guardian API, because it gives full article text by date. Each day's articles are frozen, so creator and player use the same news.
- **Creator:** gpt-oss-120b writes about 45 clues. Code and a second model (Qwen) reject weak ones. Plain code then builds thousands of valid grids and picks the one most likely to give each persona 5 or 6 words.
- **Player:** a local 9B model (Qwen 3.5). It costs nothing to run, and its model, prompt and settings are locked by a hash. Code judges every guess, so the model never sees the answers.
- **Learning:** after each round, code updates a table of how often each kind of word is solved. A model may also suggest clue-writing lessons, but code rejects any that the results don't support.

## What I rejected
- **An LLM building the grid:** code follows exact rules reliably.
- **Play-testing several puzzles and keeping the best:** that is filtering, not learning.
- **Giving the creator the ideal word mix:** it had to find this from play.
- **Judging by the five rounds alone:** an easy news day looks the same as learning.

## What the creator learned
- Direct clues to headline answers work for everyone: 23 of 25 solved in a persona's own topic, 36 of 50 in others.
- Article-only answers mostly suit that topic's fan. Oblique ones were solved 1 time in 8 by the others.
- One lesson survived: write article-only answers with direct clues, not oblique ones.

## Did it improve?
The five rounds alone don't show it: 8 of 15 games were on target, and the untrained round 1 was the best. So I compared three versions on three unseen days, playing each puzzle three times.

| Creator | Games on 5-6 | Average distance from 5-6 |
|---|---|---|
| Untrained (v0) | 2 of 27 | 2.26 |
| Table only | 10 of 27 | 1.07 |
| Table and lesson (v5) | 13 of 27 | 0.63 |

This suggests real improvement but doesn't prove it, because there are only three puzzles per version. The target isn't fully met: all three personas landed on 5-6 in only 2 of v5's 9 plays. Whether the lesson helped beyond the table is unclear.

**Final puzzles** (sports / entertainment / current affairs): 31 Dec TO FILL · 1 Jan TO FILL · 2 Jan TO FILL

## Where the player is unlike a real person
- It recalls articles through a keyword search, so it never half-remembers or forgets.
- It gets one try per word (my rule) and can't return to a clue later.
- It is poor at picking its easiest clue, often guesses words that don't fit, and mixes up first names and surnames.

## Known problems
- A name filter wrongly rejected two lessons in round 3. I kept the run, because both also cited the wrong evidence.
- After the loop, but before the evaluation, I added code rules to drop outdated or unsuitable clues. They applied equally to all three versions.
- Some vague or clumsy clues still get through. Better clue checking is what I'd work on next.
