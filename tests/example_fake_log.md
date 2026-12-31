# Improvement log

**FAKE TEST LOG: invented news and fake replies. Not a result.**

Written by code. Do not edit.

- Days: 2001-01-01, 2001-01-02, 2001-01-03, 2001-01-04, 2001-01-05
- Commit: FAKE-COMMIT
- Player hash: fake-player-hash
- Finished: 2026-12-31T11:14:57Z
- Session 1: 2026-12-31T11:14:56Z to 2026-12-31T11:14:56Z, stopped by a person
- Session 2: 2026-12-31T11:14:56Z to 2026-12-31T11:14:57Z, finished

Predicted words are the learned solve rates added up. They do not allow for giving up early.

## round-1: news of 2001-01-01, creator v0


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1D | ROBOT | Fake hint adh zq | entertainment | medium | headline |
| 2D | DRAMA | Fake hint adb zq | entertainment | medium | headline |
| 3A | ACTOR | Fake hint acb zq | sports | direct | headline |
| 4D | ENGINE | Fake hint abh zq | current_affairs | oblique | headline |
| 5D | TROPHY | Fake hint afb zq | sports | direct | headline |
| 6A | MINISTER | Fake hint acg zq | current_affairs | oblique | body |
| 7A | PILOT | Fake hint adf zq | current_affairs | oblique | headline |
| 8A | PENALTY | Fake hint aeg zq | entertainment | medium | body |

Predicted at 2026-12-31T11:14:56Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 4.0 | 33% | 5 | yes | no |
| entertainment_fan | 4.0 | 33% | 4 | no | no |
| current_affairs_fan | 4.0 | 33% | 5 | yes | no |

Attempts in order:

- sports_fan: 8A PENALTY ✓, 1D no answer ✗, 7A no answer ✗, 4D ENGINE ✓, 2D DRAMA ✓, 6A MINISTER ✓, 5D TROPHY ✓, 3A no answer ✗
- entertainment_fan: 2D no answer ✗, 1D ROBOT ✓, 7A no answer ✗, 4D ENGINE ✓, 8A no answer ✗, 5D no answer ✗, 3A ACTOR ✓, 6A MINISTER ✓
- current_affairs_fan: 8A PENALTY ✓, 7A no answer ✗, 1D ROBOT ✓, 6A no answer ✗, 3A ACTOR ✓, 5D TROPHY ✓, 2D DRAMA ✓, 4D no answer ✗

Tokens: openai/gpt-oss-120b 6000, qwen/qwen3.8-27b 9000. Working time: create 0s, play 0s, learn 0s. Checker: PASS.

State v0 → v1

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 0/0 | 1/2 | 50% | 44% |
| own, headline, medium | 0/0 | 1/2 | 50% | 44% |
| own, headline, oblique | 0/0 | 0/2 | 50% | 31% |
| own, body, medium | 0/0 | 0/1 | 50% | 29% |
| own, body, oblique | 0/0 | 0/1 | 50% | 29% |
| other, headline, direct | 0/0 | 3/4 | 50% | 66% |
| other, headline, medium | 0/0 | 3/4 | 50% | 66% |
| other, headline, oblique | 0/0 | 2/4 | 50% | 56% |
| other, body, medium | 0/0 | 2/2 | 50% | 79% |
| other, body, oblique | 0/0 | 2/2 | 50% | 79% |

Reflection: ok

- Accepted: add L1: "Give every clue one more plain detail from the story" | should be easier: words found in article text | evidence: 1D | FAKE reason

Lessons now:

- L1 (easier): Give every clue one more plain detail from the story [round 1: 1D]

## round-2: news of 2001-01-02, creator v1


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | CARGO | Fake hint bci zq | entertainment | medium | body |
| 2D | GUITAR | Fake hint bdj zq | sports | direct | headline |
| 3A | RUGBY | Fake hint bca zq | current_affairs | oblique | body |
| 3D | ROBOT | Fake hint bag zq | sports | direct | body |
| 4A | DRAMA | Fake hint bde zq | entertainment | medium | body |
| 5D | ACTOR | Fake hint bdc zq | current_affairs | oblique | body |
| 6A | TREATY | Fake hint bbe zq | current_affairs | oblique | body |
| 7A | COURT | Fake hint bad zq | sports | direct | headline |

Predicted at 2026-12-31T11:14:56Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 5.17 | 58% | 6 | yes | no |
| entertainment_fan | 4.98 | 56% | 5 | yes | no |
| current_affairs_fan | 4.48 | 45% | 2 | no | no |

Attempts in order:

- sports_fan: 5D ACTOR ✓, 2D GUITAR ✓, 6A no answer ✗, 1A CARGO ✓, 7A COURT ✓, 4A DRAMA ✓, 3A RUGBY ✓, 3D no answer ✗
- entertainment_fan: 2D GUITAR ✓, 3D ROBOT ✓, 1A no answer ✗, 6A TREATY ✓, 3A no answer ✗, 5D no answer ✗, 4A DRAMA ✓, 7A COURT ✓
- current_affairs_fan: 1A CARGO ✓, 7A no answer ✗, 3A RUGBY ✓, 6A no answer ✗, 3D no answer ✗, 4A no answer ✗, 5D no answer ✗, 2D no answer ✗

Tokens: openai/gpt-oss-120b 6000, qwen/qwen3.8-27b 9000. Working time: create 0s, play 0s, learn 0s. Checker: PASS.

State v1 → v2

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 1/2 | 3/4 | 44% | 60% |
| own, body, direct | 0/0 | 0/1 | 33% | 31% |
| own, body, medium | 0/1 | 1/3 | 29% | 36% |
| own, body, oblique | 0/1 | 1/4 | 29% | 32% |
| other, headline, direct | 3/4 | 5/8 | 66% | 60% |
| other, body, direct | 0/0 | 1/2 | 72% | 58% |
| other, body, medium | 2/2 | 5/6 | 79% | 72% |
| other, body, oblique | 2/2 | 5/8 | 79% | 62% |

Reflection: ok

- No lesson was changed.
- Rejected by code (it mentions a name from that day's news: zorbly): add : "Write more clues about stories by Zorbly and friends" | should be easier: words found in article text | evidence: 1A | FAKE reason

Lessons now:

- L1 (easier): Give every clue one more plain detail from the story [round 1: 1D]

## round-3: news of 2001-01-03, creator v2


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | TARIFF | Fake hint cej zq | entertainment | medium | headline |
| 1D | TRAILER | Fake hint cdj zq | sports | direct | headline |
| 2D | PROTEST | Fake hint cbf zq | sports | direct | headline |
| 3A | BANK | Fake hint cbc zq | sports | direct | body |
| 4A | FLOOD | Fake hint cci zq | entertainment | medium | body |
| 5A | RESCUE | Fake hint cba zq | entertainment | medium | body |
| 6D | CHIP | Fake hint cdc zq | current_affairs | oblique | body |
| 7A | WICKET | Fake hint ccb zq | sports | direct | headline |

Predicted at 2026-12-31T11:14:56Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 4.82 | 50% | 6 | yes | no |
| entertainment_fan | 4.22 | 38% | 6 | yes | no |
| current_affairs_fan | 4.8 | 50% | 6 | yes | no |

Attempts in order:

- sports_fan: 1A no answer ✗, 5A RESCUE ✓, 7A WICKET ✓, 1D no answer ✗, 6D CHIP ✓, 3A BANK ✓, 4A FLOOD ✓, 2D PROTEST ✓
- entertainment_fan: 6D CHIP ✓, 7A WICKET ✓, 5A RESCUE ✓, 1D TRAILER ✓, 1A TARIFF ✓, 4A no answer ✗, 3A no answer ✗, 2D PROTEST ✓
- current_affairs_fan: 1A TARIFF ✓, 3A BANK ✓, 5A RESCUE ✓, 6D CHIP ✓, 1D TRAILER ✓, 2D no answer ✗, 7A no answer ✗, 4A FLOOD ✓

Tokens: openai/gpt-oss-120b 4500, qwen/qwen3.8-27b 9000. Working time: create 0s, play 0s, learn 0s. Checker: PASS.

State v2 → v3

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 3/4 | 5/7 | 60% | 64% |
| own, headline, medium | 1/2 | 2/3 | 50% | 59% |
| own, body, direct | 0/1 | 1/2 | 31% | 46% |
| own, body, medium | 1/3 | 2/5 | 36% | 43% |
| own, body, oblique | 1/4 | 2/5 | 32% | 43% |
| other, headline, direct | 5/8 | 9/14 | 60% | 62% |
| other, headline, medium | 3/4 | 4/6 | 64% | 62% |
| other, body, direct | 1/2 | 2/4 | 58% | 59% |
| other, body, medium | 5/6 | 9/10 | 72% | 81% |
| other, body, oblique | 5/8 | 7/10 | 62% | 68% |

Reflection: failed: RuntimeError: FAKE outage

- No lesson was changed.

Lessons now:

- L1 (easier): Give every clue one more plain detail from the story [round 1: 1D]

## round-4: news of 2001-01-04, creator v3


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1D | ELECTION | Fake hint dch zq | sports | direct | headline |
| 2D | CAPTAIN | Fake hint ddi zq | current_affairs | oblique | body |
| 3A | GUITAR | Fake hint dbe zq | current_affairs | oblique | body |
| 4D | TUNNEL | Fake hint def zq | sports | direct | headline |
| 5A | CHIP | Fake hint dej zq | entertainment | medium | headline |
| 6D | CARGO | Fake hint dba zq | entertainment | medium | body |
| 7A | INFLATION | Fake hint dcb zq | sports | direct | headline |
| 8A | ACTOR | Fake hint ddd zq | sports | direct | headline |

Predicted at 2026-12-31T11:14:57Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 5.34 | 55% | 5 | yes | no |
| entertainment_fan | 4.87 | 50% | 6 | yes | no |
| current_affairs_fan | 4.78 | 49% | 3 | no | no |

Attempts in order:

- sports_fan: 5A no answer ✗, 8A ACTOR ✓, 1D ELECTION ✓, 3A GUITAR ✓, 6D CARGO ✓, 2D no answer ✗, 4D no answer ✗, 7A INFLATION ✓
- entertainment_fan: 6D no answer ✗, 5A CHIP ✓, 8A no answer ✗, 1D ELECTION ✓, 2D CAPTAIN ✓, 4D TUNNEL ✓, 7A INFLATION ✓, 3A GUITAR ✓
- current_affairs_fan: 8A no answer ✗, 2D no answer ✗, 1D ELECTION ✓, 3A GUITAR ✓, 5A no answer ✗, 4D no answer ✗, 6D CARGO ✓, 7A no answer ✗

Tokens: openai/gpt-oss-120b 6000, qwen/qwen3.8-27b 9000. Working time: create 0s, play 0s, learn 0s. Checker: PASS.

State v3 → v4

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 5/7 | 8/11 | 64% | 68% |
| own, headline, medium | 2/3 | 3/4 | 59% | 65% |
| own, body, medium | 2/5 | 2/6 | 43% | 39% |
| own, body, oblique | 2/5 | 3/7 | 43% | 43% |
| other, headline, direct | 9/14 | 13/22 | 62% | 58% |
| other, headline, medium | 4/6 | 4/8 | 62% | 52% |
| other, body, medium | 9/10 | 11/12 | 81% | 83% |
| other, body, oblique | 7/10 | 10/14 | 68% | 70% |

Reflection: ok

- No lesson was changed.

Lessons now:

- L1 (easier): Give every clue one more plain detail from the story [round 1: 1D]

## round-5: news of 2001-01-05, creator v4


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1D | GOAL | Fake hint eee zq | current_affairs | oblique | body |
| 2D | ENGINE | Fake hint eba zq | entertainment | medium | body |
| 3D | ISLAND | Fake hint eaa zq | sports | direct | body |
| 4A | OLYMPICS | Fake hint eed zq | entertainment | medium | headline |
| 5D | MERGER | Fake hint eei zq | sports | direct | body |
| 6D | DRAMA | Fake hint efc zq | entertainment | medium | body |
| 7A | REFEREE | Fake hint edc zq | current_affairs | oblique | body |
| 8A | SPRINT | Fake hint edd zq | sports | direct | headline |

Predicted at 2026-12-31T11:14:57Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 5.17 | 56% | 6 | yes | no |
| entertainment_fan | 4.61 | 46% | 6 | yes | no |
| current_affairs_fan | 4.83 | 51% | 3 | no | no |

Attempts in order:

- sports_fan: 1D GOAL ✓, 3D ISLAND ✓, 4A OLYMPICS ✓, 8A no answer ✗, 5D MERGER ✓, 2D no answer ✗, 7A REFEREE ✓, 6D DRAMA ✓
- entertainment_fan: 8A no answer ✗, 3D ISLAND ✓, 2D ENGINE ✓, 6D no answer ✗, 1D GOAL ✓, 7A REFEREE ✓, 4A OLYMPICS ✓, 5D MERGER ✓
- current_affairs_fan: 2D no answer ✗, 4A no answer ✗, 7A REFEREE ✓, 3D ISLAND ✓, 1D no answer ✗, 6D no answer ✗, 5D no answer ✗, 8A SPRINT ✓

Tokens: openai/gpt-oss-120b 6000, qwen/qwen3.8-27b 9000. Working time: create 0s, play 0s, learn 0s. Checker: PASS.

State v4 → v5

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 8/11 | 8/12 | 68% | 64% |
| own, headline, medium | 3/4 | 4/5 | 65% | 68% |
| own, body, direct | 1/2 | 3/4 | 46% | 59% |
| own, body, medium | 2/6 | 3/8 | 39% | 42% |
| own, body, oblique | 3/7 | 4/9 | 43% | 46% |
| other, headline, direct | 13/22 | 14/24 | 58% | 57% |
| other, headline, medium | 4/8 | 5/10 | 52% | 51% |
| other, body, direct | 2/4 | 5/8 | 60% | 64% |
| other, body, medium | 11/12 | 12/16 | 83% | 72% |
| other, body, oblique | 10/14 | 14/18 | 70% | 75% |

Reflection: ok

- No lesson was changed.

Lessons now:

- L1 (easier): Give every clue one more plain detail from the story [round 1: 1D]
