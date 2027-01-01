# Facts for the write-up

Each fact names the file, log or commit it comes from. Nothing here is read by the code. Written on 31 December 2026. The loop's last step and the first evaluation were added on 1 January 2027.

## Key choices and why

| Choice | Why | Source |
|---|---|---|
| Everything is free: Groq's free plan and a local player | The project must cost nothing | CLAUDE.md "LLM access"; commit 01af15b |
| The player runs locally | One round needs up to 24 player calls and Groq allows 100 requests a day. It also pins one exact model file | config.toml `[player]`; model digest in logs/improvement_log.json |
| One model writes clues, a different one judges them | The judge sees the article but no solve rates, readers or creator state | creator.py `QUALITY_PROMPT`, `quality_messages` |
| Code builds the grid and judges guesses, not a model | Both follow exact rules, and the same seed gives the same grid | grid.py; player.py `Board` |
| Learning has two parts: a counted table and written lessons | The table is plain counting. Lessons can carry ideas that a table cannot | learn.py; rates.py |
| Every table cell starts at Beta(1,1), and cells with little data lean on similar ones | v0 has no hidden hints. Four real plays weigh as much as the group | rates.py `new_state`, `GROUP_WEIGHT` |
| The score is the chance that EACH reader gets 5 or 6, multiplied together | An average of 5.5 can hide one reader who fails | rates.py `target_score` |
| Words never tried after giving up are not evidence | The reader never showed whether it could solve them | learn.py `update_table` |
| Predictions are logged before each game | They cannot be adjusted afterwards | "Predicted at" lines in logs/improvement_log.md |
| The measures of success were written down before the real loop | Prevents choosing the measure that looks best | CLAUDE.md "Evaluation plan"; commit e29352e |
| One scored try per word, plus one retry if a guess does not fit | Our own rule, not the assignment's | CLAUDE.md "Decisions"; player.py `take_turn` |

## What we rejected and why

| Rejected | Why | Source |
|---|---|---|
| Paying for a higher Groq plan | Cost | CLAUDE.md "LLM access"; commit 01af15b |
| A Groq model as the player | The daily request limit | commit 01af15b |
| Showing the player only the articles used in the puzzle | It would leak the answers | CLAUDE.md "Player" |
| Play-testing several puzzles and keeping the best | That is filtering, not learning | CLAUDE.md "Learning" |
| Improving the player after seeing its weaknesses | It would be tuning on results. The weaknesses are disclosed instead | commit 8dd0ad3; tests/test_player_frozen.py |
| Letting a model sort news into topics | A fixed table of Guardian sections gives the same answer every time | news.py `SECTION_TOPICS` |
| Accepting any lesson the model proposes | The model gives false reasons, see below | learn.py `rejection` |
| Fixing the "clue" bug and rerunning the loop | The scores had been seen, and the lost lessons nearly repeat L1 | decision of 31 December 2026; the run in logs/improvement_log.md was kept |

## How the player is unlike a real person

Source for this section: notes/writeup.md, from the Phase 3 checks (scripts in tests/).

- It does not reread articles. A keyword search brings back a few passages for each clue.
- It is bad at choosing its surest clue. In the test puzzle the sports fan opened with a clue it could not answer in 3 of 3 games, although it could answer five others.
- It often guesses words that do not fit: 20 of 72 turns. Its one retry was right once and empty 18 times.
- It mixes up first names and surnames shown in the same headline.

The three readers do differ. With 24 hand-written clues asked one at a time:

| Where the answer was | Own topic | Other topics |
|---|---|---|
| Only in article text | 8 of 12 | 0 of 24 |
| In a headline | 9 of 12 | 15 of 24 |

With no reading at all, they solved 5 of 72.

## Changes made after practice

The practice loop used development days only. It ran twice, and both logs are kept: logs/practice/earlier-20261231T111512/improvement_log.md and logs/practice/improvement_log.md.

| Change | Why | Source |
|---|---|---|
| The reflection reply can only name real word ids and existing lessons | In the first practice run 3 of 4 lessons were rejected on form alone | first practice log; commit e1548d5 |
| Runs keep the Mac awake | It slept for 308 seconds in the middle of a round | commit 660fa48 |
| An "easier" lesson must cite words missed more than solved, a "harder" one the reverse | The model said body clues were too easy, but they were solved 3 times and missed 3 | second practice log, round 2; commit 0dd41b6 |
| Lessons may use the word "solvers" | The filter had blocked a lesson that was only about clue style | first practice log, round 2; commit 0dd41b6 |
| The evaluation report shows results per day | The evaluation plan asks for it | commit 0dd41b6 |

The prompts and the player did not change after practice. The reasons above were wrong blocks, false claims and a sleeping computer, not the number of words solved.

Practice also showed how noisy one round is. Round 2 gave 5, 5, 5 in the first run and 7, 7, 7 in the second. It was the same day, with one lesson and new candidates between them. Source: both practice logs.

## The real loop

Source: logs/improvement_log.md, commit e29352e, tag loop-code-v1. Scores are sports / entertainment / current affairs.

| Round | Creator | Solved | Readers on 5-6 | Headline / body words |
|---|---|---|---|---|
| 1 | v0 | 5 / 5 / 5 | 3 | 4 / 4 |
| 2 | v1 | 4 / 6 / 4 | 1 | 7 / 1 |
| 3 | v2 | 3 / 4 / 5 | 1 | 7 / 1 |
| 4 | v3 | 6 / 6 / 8 | 2 | 7 / 1 |
| 5 | v4 | 7 / 7 / 6 | 1 | 6 / 2 |

- 8 of 15 games landed on 5 or 6. The best round was the untrained creator's, so **the loop itself does not show improvement**.
- The table moved the creator towards headline words. Direct clues with headline answers were solved 23 of 25 times in a reader's own topic and 36 of 50 in others, over the 5 rounds. Source: state/creator_v5.json.
- One lesson was accepted, L1: "When an answer is only in the article body, write the clue in a direct style rather than an oblique one." Only 1 of the 5 body words used after that had a direct clue.
- Six proposals were rejected: 4 by the results check, 2 by the bug below.
- **Round 5's learning:** it updated the table and changed no lesson. Its one proposal, to prefer direct over medium clues for headline answers, was rejected. The model cited all 8 words as evidence. They were solved 20 times and missed 4, but an "easier" lesson needs more misses than solves. The idea fits the table, where medium headline clues were solved 1 of 4 and 2 of 8 times. The evidence given for it did not. Source: logs/improvement_log.md, round 5.
- v5, the final state, therefore holds the table and one lesson, L1.
- The run was stopped once by a person in round 3 and resumed about two hours later. It then paused on the daily token limit before round 5's reflection. Source: the session lines in the log.

## The first evaluation

Source: logs/evaluation.md, commit ea2c7c3, tag eval-code-v1. Days 21, 22 and 23 December 2026, unseen by the loop. Each puzzle was played 3 times.

| Creator | Games on 5-6 | Average distance | Average solved | Plays with all three readers on 5-6 |
|---|---|---|---|---|
| v0 | 2 of 27 | 2.26 | 2.74 | 0 of 9 |
| Table only | 10 of 27 | 1.07 | 4.15 | 0 of 9 |
| Table and lesson (v5) | 13 of 27 | 0.63 | 5.04 | 2 of 9 |

Games on 5-6 and average distance, per day:

| Creator | 21 Dec | 22 Dec | 23 Dec |
|---|---|---|---|
| v0 | 0 of 9, 2.22 | 0 of 9, 3.22 | 2 of 9, 1.33 |
| Table only | 2 of 9, 1.0 | 5 of 9, 0.44 | 3 of 9, 1.78 |
| Table and lesson (v5) | 0 of 9, 1.33 | 6 of 9, 0.33 | 7 of 9, 0.22 |

Games on 5-6 and average distance, per reader:

| Creator | Sports | Entertainment | Current affairs |
|---|---|---|---|
| v0 | 0 of 9, 1.56 | 2 of 9, 2.56 | 0 of 9, 2.67 |
| Table only | 6 of 9, 0.33 | 0 of 9, 1.56 | 4 of 9, 1.33 |
| Table and lesson (v5) | 5 of 9, 0.44 | 4 of 9, 0.56 | 4 of 9, 0.89 |

- **v5 against v0:** v5 had the lower average distance on all 3 days. There are only 3 puzzles per creator, so this suggests improvement but does not prove it.
- **The target is not met:** all three readers landed on 5-6 in 2 of v5's 9 plays.
- **Table only against v0:** the cleanest comparison, because both chose from the same candidates. Table only was better on 2 of 3 days.
- **The lesson:** unclear. v5 was better than table only on 2 of 3 days, but it also had newly written candidates. In v5's puzzles, direct clues for body answers were solved 13 of 27 times and oblique ones 3 of 18.
- **Repeat plays:** of 27 reader-and-puzzle pairs, 11 gave the same score 3 times, 11 varied by 1 word, 4 by 2 and 1 by 3.

## Still to come

- Second evaluation (28, 29 and 30 December 2026): TO FILL
- Final puzzles (31 December 2026, 1 and 2 January 2027): TO FILL

## The "clue" name-filter bug

- **What happened:** in round 3 code rejected two lessons because each "mentions a name from that day's news: clue". Source: logs/improvement_log.md, round 3.
- **Cause:** the filter treats a word as a name if that day's news only ever writes it with a capital letter. On 16 December the exact word "clue" appeared once, at the start of a sentence. Source: learn.py `names_of_the_day`.
- **How often it could happen:** on 14 December "clues" was blocked in the same way, though no lesson was rejected for it.
- **Effect:** both lessons would have passed the other checks. They said body clues should always be direct, which is close to L1. Rounds 4 and 5, and the final state, were made without them.
- **The lessons were weak anyway:** they cited EAT and BBC as body words, but both answers were in headlines. The results check does not notice that.
- **Decision:** keep the run and disclose the bug.

## Weak clues that got through

All passed the code filters and the quality check. Files are in puzzles/loop/.

| Answer | Clue | Problem | File |
|---|---|---|---|
| BRISBANE | City where the locked house sits, north of the Queensland capital | Wrong: Brisbane is the capital. The story, a disabled child locked in a house, is also a poor subject for a game | round-4.json |
| BURNHAM | Manchester mayor whose plan targets the upper chamber | Out of date: that day's news calls him prime minister | round-4.json |
| TRUMP | Former US president who said AI limits would hurt 'brilliant geniuses' | Out of date: he was president | round-2.json |
| SHOCK | The biggest surprise of the 2027 PDC world championships, according to the article | Refers to the article, which the rules forbid | round-2.json |
| DOGS | Sniffers that police bring to music events, according to the report | Refers to the report | round-2.json |
| CHARITIES | Associated organisations that clubs hope to profit from, according to the report | Refers to the report | round-3.json |
| EAT | Verb that opens a headline about a cumbia-keyboard showdown | Only works if you have seen the headline | round-3.json |
| PENIS | Word in a worm's nickname that also names a body part | Accurate, but a matter of taste | round-3.json |

BURNHAM and TRUMP suggest that a model fills gaps from old training data instead of the article.
