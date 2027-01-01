# News crossword engine: one-page summary
 
**Devansh Sharma** · [Code](https://github.com/0xDevanshh/dubdub-assignment)
 
## Key choices
- **News:** Guardian API, for full article text by date. Each day is frozen, so creator and player use the same news.
- **Creator:** gpt-oss-120b writes about 45 clues. Code and a second model (Qwen) reject weak ones. Code then builds hundreds to thousands of valid grids and picks the one most likely to give each persona 5 or 6 words.
- **Player:** a free local 9B model (Qwen 3.5), locked by a hash. Code judges every guess, so the model never sees the answers.
- **Learning:** code updates a table of how often each kind of word is solved. A model may also suggest clue-writing lessons. Code checks that the solve counts support each new one, though not the model's reasoning.
 
## What I rejected
- **An LLM building the grid:** code follows exact rules reliably.
- **Play-testing puzzles and keeping the best:** that is filtering, not learning.
- **Giving the creator the ideal word mix:** it had to find this from play.
 
## What the creator learned
- Direct clues to headline answers work for everyone: 23 of 25 solved in a persona's own topic, 36 of 50 in others.
- Article-only answers mostly suit that topic's fan. Others solved oblique ones 1 time in 8.
- One lesson survived: write article-only answers with direct clues, not oblique ones.
 
## Did it improve?
The five rounds don't show it: 8 of 15 games were on target, and untrained round 1 was the best. An easy news day can look like learning, so I compared three frozen versions on unseen days, playing each puzzle three times.
 
| First test, 3 days | Games on 5-6 | Average distance from 5-6 |
|---|---|---|
| Untrained (v0) | 2 of 27 | 2.26 |
| Table only | 10 of 27 | 1.07 |
| Table and lesson (v5) | 13 of 27 | 0.63 |
 
Three days is a small sample, so after seeing this I added three more and committed to reporting them whatever they showed. **Second test:** TO FILL. **All six days:** TO FILL.
 
This suggests real improvement but doesn't prove it. In the first test, all three personas landed on 5-6 in only 2 of v5's 9 plays. Whether the lesson helped beyond the table is unclear.
 
**Final puzzles** (sports / entertainment / current affairs): 31 Dec TO FILL · 1 Jan TO FILL · 2 Jan TO FILL
 
## Where the player is unlike a real person
- Its memory is a keyword search: it recalls exact text or misses it completely. A person half-remembers.
- It gets one scored try per word (my rule), plus a second go if a guess doesn't fit the squares.
- It is poor at picking its easiest clue, and mixes up first names and surnames.
 
## Known problems
- A bug in my name filter read "clue" as a name and wrongly rejected two lessons. I kept the run, because both also cited wrong evidence.
- After the five rounds, I added code rules to drop outdated or unsuitable clues. They applied equally to all versions tested.
- Some vague or clumsy clues still get through. I'd work on that next.
 