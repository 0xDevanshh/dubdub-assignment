# Project: self-improving news crossword engine

Two agents. The creator turns one day's news into a 9x9 crossword with 8 words. The
player solves it as three personas. The creator improves itself between rounds using
only the play results. This is a hiring assignment: correctness, honest evidence and
explainable choices matter more than the amount of code.

Never edit check_puzzle.py.

## How to work with me
- Build one phase at a time. At the end of each phase show the acceptance output, commit, stop and wait.
- Never fake, hand-write or hand-edit a puzzle, play, metric or log entry. If something fails, show the failure.
- Keep it small: plain Python, few dependencies, no agent framework.
- After each phase, explain in simple words what you built and why, so I can defend it in an interview.
- Never print or commit API keys. Never commit full article text. Use .env, .gitignore and .env.example.

## Hard rules from the assignment
1. 9x9 grid, exactly 8 connected words. Every run of 2+ letters must be a listed word.
2. Every clue and answer comes from articles published on news_date.
3. All three personas play the same puzzle.
4. The player has no memory between puzzles, never changes and never sees the answers.
5. The creator learns only from how the player plays.
6. One command runs all 5 rounds, each on a different day, with no manual edits between them.
7. The final run is 3 unseen days, including the day before submission.
8. Target: EACH persona solves 5 or 6 words. An average of 5.5 across personas is not success.

| Persona | Reads in full | Everything else | Gives up after |
|---|---|---|---|
| sports_fan | sports | headlines only | 3 misses in a row |
| entertainment_fan | entertainment | headlines only | 4 misses in a row |
| current_affairs_fan | current_affairs | headlines only | 6 misses in a row |

## Architecture

### LLM access (llm.py)
- This project must cost nothing. Never use a paid model, plan or service.
- Player: local qwen3.5:9b-q4_K_M through Ollama's native chat API, so the context size is set explicitly. Same model file, settings and prompt for every run. Log the model digest with the player hash.
- Creator and reflection: Groq openai/gpt-oss-120b, free plan.
- Quality check: Groq qwen/qwen3.8-27b, free plan. It is a preview model, so the name lives in config.
- Providers, model names, limits and budgets live in config.toml.
- Free limits per model: 10 requests/min, 100 requests/day, 8K tokens/min, 200K tokens/day. llm.py tracks usage, waits when needed, and stops cleanly so a run can resume from cache. It also stops if Groq reports limits above the free plan's.
- Budget per puzzle: at most 22K tokens on gpt-oss-120b (creator and reflection together) and 15K on qwen. Every request, including its maximum output, stays under 8K tokens.
- Validate JSON output in code, with limited retries. On a 429, wait for the time in the response headers.
- Cache responses on disk by full request plus a repeat number, so a crashed run resumes. Repeated plays use different repeat numbers.
- Log tokens per run.

### News (news.py)
- Guardian Open Platform API: headline and body text by date, cached to disk. Respect rate limits.
- Freeze each day's article pool BEFORE the creator runs. Creator and player use the same frozen pool.
- Map Guardian sections to topics in code, not with an LLM: sports, entertainment, current_affairs, other.
- published_date is the article's UTC publication date. Refuse to run on a UTC day that has not ended.
- Drop live blogs, quizzes, crosswords, galleries and very short pieces.

### Creator (creator.py, grid.py)
0. Reading (code): a fixed number of articles per topic, headline and opening paragraphs only, chosen by a fixed rule, so each request fits the 8K limit. The player still searches ALL its permitted reading.
1. Candidates (LLM): about 40 answer/clue candidates across topics, each with answer, clue, article id, supporting fact and clue style (direct / medium / oblique).
2. Filter (code): answers A-Z only, 3-9 letters, unique, present in the source article. A clue must not contain ANY answer as a substring once spaces and punctuation are removed (ACTOR fails inside "factory"). Tag each candidate headline if its answer appears in any headline that day, otherwise body.
3. Quality check (separate LLM call, pass/fail, never sees solve rates): clue is supported by the article, points to one answer, makes sense on its own, and does not make fun of a tragedy.
4. Grid (code, no LLM): randomised placement with restarts builds MANY valid 8-word grids. Keep the best selection score.
5. Selection score: for each persona, the probability of solving 5 or 6 words from the learned solve rates (Poisson-binomial). Score = product across the three personas. Break ties by topic variety, number of crossings, and at most 2 words per article.

### Player (player.py)
- Receives only: persona, permitted reading, clues, word lengths and positions, and visible crossing letters. Answers, source URLs, topics, candidate tags and creator state must never reach the prompt.
- Permitted reading = full text of EVERY pool article in the persona's own topic, plus ALL headlines of the day. Never narrow it to the articles used in the puzzle; that leaks the answers.
- The persona "recalls" instead of rereading everything each turn: code runs a fixed keyword search (BM25), using only the clue text, over all permitted reading. The prompt gets the top passages and headlines for each unsolved clue. Fix the search settings before the loop. On development days only, report how often the recalled text contains the answer.
- Each step: pick the unsolved word it is most confident about, then guess or give an empty guess. One attempt per word.
- Code, not the LLM, judges guesses, reveals letters of correct words only, counts misses in a row, stops at the limit, and sets gave_up and words_solved.
- Answer only from the recalled reading, visible letters and ordinary vocabulary.
- Log a hash of the player prompt and config every round to prove it never changed.

### Learning (learn.py, state/creator_vN.json)
Round N reads version N-1 and writes version N. Two parts change:
a) Solve-rate table: a Beta posterior per cell of (word in persona's topic?) x (headline / body) x (clue style). Every cell starts at Beta(1,1). Words never attempted because the persona gave up count as unsolved in the score, but are NOT evidence for the solve rate.
b) Lessons: an LLM reads the transcripts and current state and proposes at most 2 changes as JSON (add, revise or retire a lesson about picking answers or writing clues), citing word ids as evidence. Code rejects lessons that mention specific people, answers or events from that day, or that touch the player, checker or hard rules.

- Do not hardcode a winning word mix or tuned solve rates anywhere, including prompts, comments and defaults.
- Do not make v0 deliberately bad. It is the honest system with nothing learned yet.
- Do not play-test several puzzles and keep the best one. That is filtering, not learning.

### Commands (run.py)
- python run.py loop --days d1,d2,d3,d4,d5 : resets to v0 and runs 5 rounds
- python run.py final --days d1,d2,d3 : uses the learned state, frozen
- python run.py evaluate --days ... : the experiment below
- python run.py practice --days ... : the loop on development days only, saved in practice folders the real loop never reads
- python run.py limits : what is left of the free daily limits
- Every puzzle is checked with check_puzzle.py automatically. If creation fails, retry within a limit, log it, then fail loudly.

### Improvement log (logs/improvement_log.md and .json)
Written by code. One entry per round: news date, words solved per persona, who gave up, state version before and after, exact changes to the table and lessons with evidence, and player hash.

## Is the improvement real?
Five rounds on five different days cannot prove improvement, because an easy news day looks the same as learning. So:
- Compare frozen v0 and the frozen final state on the SAME evaluation days, none used in the 5 rounds.
- Play each puzzle 3 times to measure player randomness.
- Report the share of persona-games landing on 5-6, average distance from 5-6, and results per persona.
- If budget allows, add one ablation: solve-rate table only, without lessons.
- Report the result whatever it is. The sample is small, so state the counts and do not overclaim.

## Evaluation plan
Written on 31 December 2026, before the real loop, so before any real result.
- Main measure: share of persona-games with 5 or 6 words solved.
- Second measure: average distance from the 5-6 range (0 if inside it, 1 for 4 or 7, 2 for 3 or 8, and so on).
- Compare three creators: v0, table only, and the full final version, on 2026-12-21, 2026-12-22 and 2026-12-23, 3 plays each.
- Report results per day and per persona. The 3 repeats of a puzzle are not independent, so say clearly that there are only 3 puzzles per creator.
- Report the result whatever it is.

Second evaluation, added on 1 January 2027 after seeing the first result:
- Days 2026-12-28, 2026-12-29 and 2026-12-30, with the same frozen code (tag eval-code-v1), creators, measures and 3 plays per puzzle.
- It was added after seeing the first result, because 3 days is a small sample. We say so openly.
- Report the first 3 days, the new 3 days and all 6 together, whatever they show. No more evaluation days will be added after this.

## Keep days separate
- Development days: 2026-12-08, 2026-12-09. Debugging and prompt work only.
- Loop days: 2026-12-14 to 2026-12-18. The 5 rounds.
- Evaluation days: 2026-12-21, 2026-12-22, 2026-12-23. V0 against final.
- Second evaluation days: 2026-12-28, 2026-12-29, 2026-12-30.
- Final days: 2026-12-31, 2027-01-01, 2027-01-02. Run once, last, on 3 January 2027 after 05:30 IST, never earlier.
Do not look at news from loop, evaluation or final days while developing. If code or prompts change after the loop, rerun the loop from v0.

## Phases
1. News. Accept: for both development days, print article counts per topic and 5 sample headlines per topic, and confirm bodies and dates are present.
2. Grid, no LLM. Accept: tests pass, including 100 generated grids that satisfy the grid and numbering logic of check_puzzle.py, plus bad adjacency and disconnected cases.
3. Player. Accept: tests for miss streaks, giving up and scoring; a test proving no answer or source leaks into the prompt; one real game per persona on a hand-made development puzzle, with full prompts shown.
4. Creator v0. Accept: each development day gives a PASS puzzle. Show all clues so I can judge whether they are fun.
5. Learning loop. Accept: a loop on development days completes from one command, state changes make sense, and the log is readable.
6. Freeze, then real runs. Tag the commit. Run loop, evaluation, then final.
7. Package. README with setup and run steps, final-1.json to final-3.json, improvement log, material for the one-page write-up, and a simple HTML page where a person can play the 3 puzzles.

## Decisions
- A new or revised lesson needs evidence that supports it: "easier" must cite words missed more often than solved, "harder" the reverse, counting only real attempts by all three personas. Ties are rejected. Retiring a lesson has no such check.
- From tag loop-code-v1 the prompts, settings, learning method and player are frozen.
- Deliberate exception to "if code or prompts change after the loop, rerun the loop from v0" (1 January 2027, after tag loop-complete, before any evaluation or final puzzle). The 5-round loop ran WITHOUT these rules, and creator v5 learned without them. Code now also drops: clues that refer to their source; clues that say "former" or give a public office when the full article does not; crude answers; and, before the 18 articles are chosen, stories whose headline or opening has a severe word about death, violence, abuse, neglect, captivity or serious injury. The reason is the weak clues we read in the loop puzzles (wrong, out of date, tasteless), not the scores. The rules are the same for v0, table only and full. Prompts, learned state and player did not change. Disclose it.
- Changed at the same time: the gpt-oss-120b budget per puzzle went from 20K to 22K so the extra call for candidates fits, and after that call 16 candidates are enough instead of 24.
- From tag eval-code-v1 these rules are frozen too.
- Recall design (keyword search, model sees only the top passages): approved. Disclose it in the write-up as a way the player is unlike a real person.
- Submission is planned for 3 January 2027 (moved from 2 January on 1 January, before any final puzzle was made), so the final days are 2026-12-31, 2027-01-01 and 2027-01-02. The final command takes dates as arguments so they can change.
- One attempt per word is our own rule, not the assignment's. Disclose it.
- Final puzzles are played exactly once per persona. Repeat plays are for evaluation only.
- A hand-made puzzle is allowed only as a clearly labelled test fixture in tests/. It never counts as a result.

### Git rules
1. Repo: https://github.com/0xDevanshh/dubdub-assignment (remote "origin", branch main).
2. Identity is set for this repo only, never --global: user.name "0xDevanshh", user.email "sharmadevansh563@gmail.com".
3. The repo owner is the only author and committer. No "Co-Authored-By", "Generated with" or similar lines in commit messages.
4. Small, logical commits with clear messages that say what changed. No messages like "update" or "fix".
5. Push to origin main after committing, once tests pass.
6. Never force push. If the remote already has commits, fetch and integrate them safely. If a push or login fails, show the error and stop. Never ask for a token in chat.
7. The pre-push hook (hooks/pre-push, turned on with core.hooksPath) scans the exact branches and tags being pushed. Before every push, check the files and commits being pushed for API keys, .env, cached articles and full article text. If any are found, stop and say so.
