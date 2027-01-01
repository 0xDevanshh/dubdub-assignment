# Self-improving news crossword

Two AI agents. The **creator** turns one day's Guardian news into a 9x9 crossword with 8 words. The **player** solves it as three different readers. After each puzzle the creator updates itself, using only how the player did. The target is that **each** reader solves 5 or 6 of the 8 words.

To play, open [play.html](play.html). It needs no server and no internet. *The page currently holds the assignment's sample puzzle. TO FILL: the three final puzzles.*

## Results

**The 5-round loop** (14 to 18 December 2026). Words solved by each reader, out of 8:

| Round | Creator | Sports | Entertainment | Current affairs | Readers on 5-6 |
|---|---|---|---|---|---|
| 1 | v0 | 5 | 5 | 5 | 3 |
| 2 | v1 | 4 | 6 | 4 | 1 |
| 3 | v2 | 3 (gave up) | 4 | 5 | 1 |
| 4 | v3 | 6 | 6 | 8 | 2 |
| 5 | v4 | 7 | 7 | 6 | 1 |

8 of 15 games landed on 5 or 6, and the untrained round 1 was the best, so the loop alone does not show improvement. Source: [logs/improvement_log.md](logs/improvement_log.md).

**First evaluation** (21 to 23 December 2026). Three creators on the same unseen days, each puzzle played 3 times:

| | v0 (untrained) | Learned table only | Table and lessons (v5) |
|---|---|---|---|
| Persona-games with 5 or 6 solved | 2 of 27 | 10 of 27 | 13 of 27 |
| Average distance from 5-6 | 2.26 | 1.07 | 0.63 |
| Plays with all three readers on 5-6 | 0 of 9 | 0 of 9 | 2 of 9 |

This suggests improvement but does not prove it: there are only 3 puzzles per creator. Source: [logs/evaluation.md](logs/evaluation.md).

**Second evaluation** (28 to 30 December 2026): TO FILL

**Final puzzles** (news of 2026-12-31, 2027-01-01 and 2027-01-02, run on 3 January 2027), words solved by each reader: TO FILL

How success is judged was fixed before the real loop. A second evaluation, on 2026-12-28 to 2026-12-30, was added after seeing the first result, because 3 days is a small sample. See "Evaluation plan" in [CLAUDE.md](CLAUDE.md).

## How it works

```
   one day's Guardian news, frozen
        |                    |
        v                    v
  +-----------+  puzzle  +----------------------------------+
  |  CREATOR  | -------> |  PLAYER, as three readers        |
  +-----------+          |  sports / entertainment / current|
        ^                +----------------------------------+
        |                    |
        |                    |  guesses, right or wrong, gave up
        |   +---------+      |
        +---|  LEARN  |<-----+
   next     +---------+
   version  1. solve-rate table, updated by code
            2. lessons, proposed by a model and checked by code
```

**Creator.** gpt-oss-120b on Groq writes candidate clues. Code removes those that break a rule. A second model, qwen3.8-27b, passes or fails the rest. Code then builds thousands of valid grids and keeps the one most likely to give each reader 5 or 6, according to the learned solve rates.

**Player.** qwen3.5 9B runs on your own computer, with the same model file, prompt and settings for every game. Each reader has every headline, plus the full articles of its own topic. For each clue a keyword search finds the passages it "remembers". The player never sees answers, remembers nothing between puzzles, and stops after too many misses in a row: 3 for sports, 4 for entertainment, 6 for current affairs.

## Setup

You need Python 3.11 or newer (built and tested on 3.14), [Ollama](https://ollama.com), about 7 GB of free disk space, and two free API keys. It was built on a Mac with an M4 chip and 16 GB of memory.

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

ollama serve                       # leave this running in its own terminal
ollama pull qwen3.5:9b-q4_K_M      # 6.6 GB, once

cp .env.example .env               # then put your two keys in .env
```

| Key in `.env` | Where to get it | Used for |
|---|---|---|
| `GUARDIAN_API_KEY` | open-platform.theguardian.com | the news |
| `GROQ_API_KEY` | console.groq.com, free plan | creator, quality check, reflection |

If `ollama serve` says "address already in use", Ollama is already running (the desktop app starts it), so go on to the next line.

The run commands stop with a clear message if Ollama is not running, if the player's model or settings differ from the frozen ones, or if there is uncommitted code.

## Commands

| Command | What it does |
|---|---|
| `.venv/bin/python run.py loop --days d1,d2,d3,d4,d5` | Starts from v0 and runs 5 rounds, one day each |
| `.venv/bin/python run.py evaluate --days d1,d2,d3` | Compares v0, table only and the full version on the same days, 3 plays each |
| `.venv/bin/python run.py evaluate --days d1,d2,d3 --only-v0` | Only creates the v0 puzzles, which can be done before the loop |
| `.venv/bin/python combine/evaluations.py` | Reports the first 3 evaluation days, the second 3 and all 6, once both have finished |
| `.venv/bin/python run.py final --days d1,d2,d3` | Makes the 3 final puzzles with the learned state, each played once |
| `.venv/bin/python run.py practice --days d1,d2` | The loop on development days, in separate folders |
| `.venv/bin/python run.py limits` | What is left of the free daily limits. It counts only calls made from this folder |
| `.venv/bin/python check_puzzle.py FILE` | The assignment's checker |
| `.venv/bin/python play/build.py` | Puts the 3 final puzzles into play.html (`--sample` for the sample) |
| `.venv/bin/python -m pytest` | The tests. They need no model and no network. 24 are skipped until the development-day news is cached |

Days look like `2026-12-14`, must be over in UTC, and may not be used by two kinds of run. `loop`, `evaluate` and `practice` accept `--fresh`, which moves an earlier run aside and starts again. `final` does not, because it is meant to happen once. This repository holds our finished loop and evaluation, so in a new clone those commands need `--fresh`.

## Free limits and resuming

Everything runs on free plans. For each model Groq allows 10 requests a minute, 100 requests a day, 8,000 tokens a minute and 200,000 tokens a day. One loop round uses about 17,000 gpt-oss-120b tokens and takes about 8 minutes.

- For a short wait, the program sleeps and carries on.
- For a wait over 15 minutes, it saves its work, says how long to wait, and stops.
- After any stop, including Ctrl-C, **run the same command again**. Finished puzzles and games are kept, and finished model calls come from the cache.
- It refuses to resume if the code, settings or days have changed, so one run never mixes two versions.

The daily limit counts the last 24 hours, not a calendar day.

## Folders

| Path | Contents |
|---|---|
| `run.py` | The commands |
| `news.py` | Downloads, filters and freezes one day's news |
| `creator.py`, `grid.py`, `rates.py` | Clues, grids, and the chance of 5 or 6 |
| `player.py`, `ollama.py` | The player and its local model. Frozen since tag `player-v1` |
| `learn.py` | Table updates, the reflection call and the lesson checks |
| `llm.py` | Groq calls: cache, limits, retries |
| `report.py` | Writes the readable logs |
| `config.toml` | Models, limits and settings |
| `logs/improvement_log.md` | The real loop, round by round |
| `logs/evaluation.md` | The evaluation, puzzle by puzzle |
| `logs/final.md` | TO FILL, written by the final run |
| `combine/` | Puts both evaluations in one report |
| `hooks/` | A scan for keys and article text before each push. Optional: `git config core.hooksPath "$PWD/hooks"` |
| `WRITEUP.md` | The one-page summary |
| `state/creator_v0.json` onwards | What the creator knew after each round |
| `puzzles/` | Every puzzle, by kind of run |
| `final/final-1.json` to `final-3.json` | TO FILL, the puzzles to submit |
| `play/`, `play.html` | The playable page and its build script |
| `tests/` | Tests, plus hand-made fixtures labelled as test data |
| `NOTES.md` | Facts for the write-up, each with its source |

`practice` folders hold a rehearsal on development days. The real loop never reads them. Cached news, transcripts and creator reports contain article text, so they stay out of Git.

## Known problems

- **The player is not a person.** It searches its reading by keyword and sees only the best matches. It is bad at choosing its surest clue and often guesses words that do not fit.
- **Some weak clues get through**, including a few that are wrong or out of date. NOTES.md lists the ones found.
- **The name filter for lessons is too strict on some days.** It wrongly rejected two lessons in round 3 of the real loop.
- **Lesson checks count results, not reasoning.** A lesson can pass with a false explanation.
- **Style labels are loose.** The model often calls a plain clue "oblique", which blurs the solve-rate table.
- **The samples are small**: 5 loop puzzles, and 3 evaluation puzzles for each creator.
- **On a Mac, keep the lid open during a run.** The program prevents idle sleep only.
