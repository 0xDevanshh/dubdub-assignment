# Self-improving news crossword

Two AI agents. The **creator** turns one day's Guardian news into a 9x9 crossword with 8 words. The **player** solves it as three different readers. After each puzzle the creator updates itself, using only how the player did. The target is that **each** reader solves 5 or 6 of the 8 words.

To play, open [play.html](play.html). It needs no server and no internet. *The page currently holds the assignment's sample puzzle. TO FILL: the three final puzzles.*

## Results

| | v0 (untrained) | Learned table only | Table and lessons |
|---|---|---|---|
| Persona-games with 5 or 6 solved | TO FILL | TO FILL | TO FILL |
| Average distance from 5-6 | TO FILL | TO FILL | TO FILL |

Final puzzles (news of 2026-12-31, 2027-01-01 and 2027-01-02, run on 3 January 2027), words solved by each reader: TO FILL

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

The run commands stop with a clear message if Ollama is not running, if the player's model or settings differ from the frozen ones, or if there is uncommitted code.

## Commands

| Command | What it does |
|---|---|
| `.venv/bin/python run.py loop --days d1,d2,d3,d4,d5` | Starts from v0 and runs 5 rounds, one day each |
| `.venv/bin/python run.py evaluate --days d1,d2,d3` | Compares v0, table only and the full version on the same days, 3 plays each |
| `.venv/bin/python run.py evaluate --days d1,d2,d3 --only-v0` | Only creates the v0 puzzles, which can be done before the loop |
| `.venv/bin/python run.py final --days d1,d2,d3` | Makes the 3 final puzzles with the learned state, each played once |
| `.venv/bin/python run.py practice --days d1,d2` | The loop on development days, in separate folders |
| `.venv/bin/python run.py limits` | What is left of the free daily limits |
| `.venv/bin/python check_puzzle.py FILE` | The assignment's checker |
| `.venv/bin/python play/build.py` | Puts the 3 final puzzles into play.html (`--sample` for the sample) |
| `.venv/bin/python -m pytest` | The tests. They need no model and no network. 24 are skipped until the development-day news is cached |

Days look like `2026-12-14`, must be over in UTC, and may not be used by two kinds of run. `loop`, `evaluate` and `practice` accept `--fresh`, which moves an earlier run aside and starts again. `final` does not, because it is meant to happen once.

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
| `logs/evaluation.md`, `logs/final.md` | TO FILL, written by those commands |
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
