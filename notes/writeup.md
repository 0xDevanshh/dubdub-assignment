# Material for the one-page write-up

For people only. No code reads this file, and nothing in it may reach the creator.

## Where the player is unlike a real person
- It does not reread articles. A keyword search brings back a few passages per clue, and the model sees only those.
- It is bad at choosing its surest clue. In the test puzzle the sports fan opened with a clue it could not answer in 3 of 3 games, although it could answer five others. With a miss limit, order matters.
- It often guesses words that do not fit the squares: 20 of 72 turns. Its one correction was right once and empty 18 times.
- It mixes up first names and surnames shown in the same headline.
- It gets one scored attempt per word. That is our rule, not the assignment's.

## Evidence that the personas read differently (24 hand-written clues, asked alone)
- Answer only in article text: 8/12 solved in the persona's own topic, 0/24 in other topics.
- Answer in a headline: 9/12 in the own topic, 15/24 in other topics.
- With no reading at all: 5/72.
- The clues were committed before the player was finished, and neither has changed since.

## Creator v0 on the development days
- First prompts (commit 4cf7b12, files creator-dev-a): both days gave a puzzle that passes the checker. Weak points: 75 of 93 candidate answers came from headlines, "oblique" clues were mostly plain, and some clues used half a name or added facts.
- Tightened prompts (creator-dev-b): FAILED on 8 December and never reached 9 December. The quality model did not return one verdict per item for a batch, 3 times. 11 of 46 clues also contained their own answer. No puzzle came from this version.
- Third prompts (creator-dev-c): 8 December met every target: checker PASS, 38 candidates left, 13 of them body answers. 9 December FAILED after its first call. Groq answered HTTP 400 because the model left the style out of one candidate, and llm.py treats a 400 as final instead of retrying it like other bad JSON.
- Final prompts (creator-dev-d, tag creator-v0): 9 December met every target: checker PASS, 37 candidates left, 9 of them body answers. 8 December was made with these prompts in the practice loop.

## Practice loop on the development days (not a result)
- First run: worked from start to finish, but code rejected all 4 proposed lessons. 3 of them cited sentences instead of word ids, or a lesson that did not exist. The reply format now only allows real ids.
- It was interrupted during round 1's second game and resumed with the same command: same puzzle, same prediction, and the finished game was not replayed.
- Second run: lessons were accepted. Words solved were 2, 2, 3 in round 1 and 7, 7, 7 in round 2, against about 4 predicted. In the first run round 2 gave 5, 5, 5, also on 9 December, from the same table without a lesson. One lesson and a new set of candidates changed the scores a lot, so single rounds say little.
- The reflection model gives false reasons. In round 2 it said that body clues were too easy (NYONI, NETFLIX). They were solved 3 times out of 6, while the oblique headline clues were solved 18 times out of 18. Code checked that the ids exist, not that the claim is true.

## What changed after the practice loop, and why (31 December 2026, before the real loop)
- Code now compares a lesson's claim with the results of the words it cites: "easier" needs more misses than solves, "harder" more solves than misses, and ties are rejected. Reason: the model said body clues were too easy when they were solved 3 times and missed 3 times. With this check, practice lesson L1 (0 solved, 6 missed) is still accepted and L2 (3 and 3) is rejected.
- Lessons may use the word "solvers". Reason: the filter had blocked a lesson that was only about clue style.
- The evaluation report also shows results per day.
- The prompts, the settings and the player did not change. The reason for each change was a false claim or a wrong block, not the number of words solved.
- Still not checked: whether a reason is true beyond the counts, and whether retiring a lesson is justified.

## What changed after the loop, and why (1 January 2027, before the evaluation)
- Code rules for clues were added after reading the loop puzzles. The reason was weak clues, not scores: TRUMP "former", BURNHAM "mayor", BRISBANE (a child kept locked up), PENIS, and clues that said "according to the report". CLAUDE.md "Decisions" has the list. The loop ran without them.
- Tested on the saved candidates of the 5 loop days without model calls: they leave 27, 27, 24, 26 and 23 candidates. TRUMP and BURNHAM are caught, and the BRISBANE story is no longer read.
- Good clues they also lose: WENGER, ARTETA and CUSHING ("former" is true, but the article does not say it clearly enough for the code), RIVALS (a television drama), REEF and CORAL (coral was "killed").
- An office passes if the article gives it to anybody, so a wrong person can still get it.
- One v5 puzzle was made on 8 December to see that the changed code runs. It was never played: puzzles/creator-livecheck-TEST-2026-12-08-v5.json.

## Dates still to come (decided 1 January 2027, after the first evaluation)
- Final puzzles: news of 2026-12-31, 2027-01-01 and 2027-01-02, run once on 3 January 2027 after 05:30 IST, the day of submission.
- A second evaluation uses 2026-12-28, 2026-12-29 and 2026-12-30. It was added after seeing the first result, because 3 days is a small sample. The first 3 days, the new 3 and all 6 together are reported, whatever they show.
