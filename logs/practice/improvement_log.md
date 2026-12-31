# Improvement log (PRACTICE)

**PRACTICE RUN on development days. This is not a result and the real loop never reads it.**

Written by code. Do not edit.

- Days: 2026-12-08, 2026-12-09
- Commit: 660fa48c2edf844c0e49d9e726562df0d542671b
- Player hash: b884149c2239433c816af70b94a940902b6c2b0d201a2993db5c32d95f04de2e
- Finished: 2026-12-31T11:41:55Z
- Session 1: 2026-12-31T11:33:51Z to 2026-12-31T11:41:55Z, finished

Predicted words are the learned solve rates added up. They do not allow for giving up early.

## round-1: news of 2026-12-08, creator v0


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | RENTING | Australian retirees say finding a place to live has become unaffordable | current_affairs | direct | headline |
| 1D | REFORM | Party led by a former EU referendum champion signs a local anti-immigration deal | current_affairs | direct | headline |
| 2D | STEWART | Late-night host who mocked Nvidia founder’s congressional grilling | entertainment | direct | headline |
| 3D | PSG | Paris club that survived thanks to Pacho’s late intervention | sports | oblique | headline |
| 4A | OPTIMISM | Mood the United manager is trying to restore at the home ground | sports | medium | body |
| 5D | MATHIS | Singer whose greatest-hits set a 490-week chart record before Floyd’s 1983 breakthrough | entertainment | medium | body |
| 6A | RAPHINHA | Brazilian winger who netted the winner against Manchester City | sports | direct | headline |
| 7A | PETTS | Comedian who confessed industrial-scale binge-drinking on Taskmaster | entertainment | direct | headline |

Predicted at 2026-12-31T11:33:59Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 4.0 | 33% | 2 | no | yes |
| entertainment_fan | 4.0 | 33% | 2 | no | no |
| current_affairs_fan | 4.0 | 33% | 3 | no | no |

Attempts in order:

- sports_fan: 3D PSG ✓, 7A CHLOE ✗, 1A CIVILSOCIETY did not fit, then no answer ✗, 6A RAPHINHA ✓, 1D LIONS did not fit, then no answer ✗, 2D TRUMP did not fit, then no answer ✗, 4A SPIRIT did not fit, then no answer ✗
- entertainment_fan: 7A CHLOEPETTS did not fit, then no answer ✗, 5D JOHNNY ✗, 2D LEAGUE did not fit, then no answer ✗, 3D PSG ✓, 4A SPIRIT did not fit, then no answer ✗, 6A RAPHINHA ✓, 1A STREAMING did not fit, then no answer ✗, 1D no answer ✗
- current_affairs_fan: 1A RENTING ✓, 1D AFD did not fit, then no answer ✗, 7A CHLOE ✗, 2D JENSENHUANG did not fit, then no answer ✗, 3D PSG ✓, 6A RAPHINHA ✓, 4A SPIRIT did not fit, then no answer ✗, 5D PINKFLOYD did not fit, then no answer ✗

The candidates came from the cache: an earlier run had asked for exactly the same thing.

Tokens: openai/gpt-oss-120b 1796, qwen/qwen3.8-27b 0. Working time: create 8s, play 0s, learn 1s. Checker: PASS.

State v0 → v1

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 0/0 | 2/5 | 50% | 46% |
| own, headline, oblique | 0/0 | 1/1 | 50% | 57% |
| own, body, medium | 0/0 | 0/2 | 50% | 25% |
| other, headline, direct | 0/0 | 2/10 | 50% | 28% |
| other, headline, oblique | 0/0 | 2/2 | 50% | 55% |
| other, body, medium | 0/0 | 0/3 | 50% | 20% |

Reflection: ok

- Accepted: add L1: "When a clue comes from the article body, make it a direct‑style clue rather than medium or oblique." | should be easier: body‑sourced clues | evidence: 4A, 5D | Medium‑style body clues (4A OPTIMISM, 5D MATHIS) were unsolved by all solvers, while the only body clue that succeeded (6A RAPHINHA) was direct.

Lessons now:

- L1 (easier): When a clue comes from the article body, make it a direct‑style clue rather than medium or oblique. [round 1: 4A; round 1: 5D]

## round-2: news of 2026-12-09, creator v1


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | BBC | Broadcaster that could ‘shrink to insignificance’ without licence-fee reform | current_affairs | oblique | headline |
| 2D | CUMMINS | Australia captain who walked out amid boos in Perth | sports | oblique | headline |
| 3D | NETFLIX | Streaming giant’s adaptation leads the 2027 Aacta nod count | entertainment | direct | body |
| 4D | NANDY | Culture secretary who warned the broadcaster could cease to exist without reform | current_affairs | medium | headline |
| 5D | FARAGE | Brexit campaigner who offered dialogue with Germany’s AfD | current_affairs | oblique | headline |
| 6D | NYONI | Porto player whose deflection set up the winning goal | sports | direct | body |
| 7A | FED | Central bank that voted for a second rate rise this year | current_affairs | oblique | headline |
| 8A | ARSENAL | Team whose manager Mikel Arteta lamented a six-game winless streak | sports | oblique | headline |

Predicted at 2026-12-31T11:37:23Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 3.84 | 29% | 7 | no | no |
| entertainment_fan | 3.81 | 28% | 7 | no | no |
| current_affairs_fan | 3.92 | 31% | 7 | no | no |

Attempts in order:

- sports_fan: 6D NYONI ✓, 8A ARSENAL ✓, 1A BBC ✓, 7A FED ✓, 2D CUMMINS ✓, 5D FARAGE ✓, 4D NANDY ✓, 3D no answer ✗
- entertainment_fan: 1A BBC ✓, 7A FED ✓, 8A ARSENAL ✓, 6D JOTA did not fit, then no answer ✗, 5D FARAGE ✓, 4D NANDY ✓, 3D NETFLIX ✓, 2D CUMMINS ✓
- current_affairs_fan: 7A FED ✓, 1A BBC ✓, 8A ARSENAL ✓, 2D CUMMINS ✓, 3D NETFLIX ✓, 4D NANDY ✓, 6D JONES did not fit, then no answer ✗, 5D FARAGE ✓

Tokens: openai/gpt-oss-120b 16320, qwen/qwen3.8-27b 8521. Working time: create 202s, play 272s, learn 1s. Checker: PASS.

State v1 → v2

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, medium | 0/0 | 1/1 | 50% | 69% |
| own, headline, oblique | 1/1 | 6/6 | 57% | 82% |
| own, body, direct | 0/0 | 2/2 | 33% | 62% |
| other, headline, medium | 0/0 | 2/2 | 40% | 70% |
| other, headline, oblique | 2/2 | 12/12 | 55% | 87% |
| other, body, direct | 0/0 | 1/4 | 30% | 29% |

Reflection: ok

- Accepted: retire L1: "" (was: "When a clue comes from the article body, make it a direct‑style clue rather than medium or oblique.") | should be harder: body clues | evidence: 6D, 3D | Body‑sourced clues were always direct, leading to very high solve rates; removing this rule allows harder styles for body clues.
- Accepted: add L2: "When a clue is taken from the article body, use a medium‑style clue rather than a direct one." | should be harder: body clues | evidence: 6D, 3D | Switching body clues to medium style introduces more abstraction, reducing the ease that direct body clues provided.

Lessons now:

- L2 (harder): When a clue is taken from the article body, use a medium‑style clue rather than a direct one. [round 2: 6D; round 2: 3D]
