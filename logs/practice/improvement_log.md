# Improvement log (PRACTICE)

**PRACTICE RUN on development days. This is not a result and the real loop never reads it.**

Written by code. Do not edit.

- Days: 2026-12-08, 2026-12-09
- Commit: c8dff18f8df183dc7e06af04828cb47e8af127c4
- Player hash: b884149c2239433c816af70b94a940902b6c2b0d201a2993db5c32d95f04de2e
- Finished: 2026-12-31T11:32:38Z
- Session 1: 2026-12-31T11:15:12Z to 2026-12-31T11:20:20Z, stopped by a person
- Session 2: 2026-12-31T11:20:30Z to 2026-12-31T11:32:38Z, finished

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

Predicted at 2026-12-31T11:18:32Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 4.0 | 33% | 2 | no | yes |
| entertainment_fan | 4.0 | 33% | 2 | no | no |
| current_affairs_fan | 4.0 | 33% | 3 | no | no |

Attempts in order:

- sports_fan: 3D PSG ✓, 7A CHLOE ✗, 1A CIVILSOCIETY did not fit, then no answer ✗, 6A RAPHINHA ✓, 1D LIONS did not fit, then no answer ✗, 2D TRUMP did not fit, then no answer ✗, 4A SPIRIT did not fit, then no answer ✗
- entertainment_fan: 7A CHLOEPETTS did not fit, then no answer ✗, 5D JOHNNY ✗, 2D LEAGUE did not fit, then no answer ✗, 3D PSG ✓, 4A SPIRIT did not fit, then no answer ✗, 6A RAPHINHA ✓, 1A STREAMING did not fit, then no answer ✗, 1D no answer ✗
- current_affairs_fan: 1A RENTING ✓, 1D AFD did not fit, then no answer ✗, 7A CHLOE ✗, 2D JENSENHUANG did not fit, then no answer ✗, 3D PSG ✓, 6A RAPHINHA ✓, 4A SPIRIT did not fit, then no answer ✗, 5D PINKFLOYD did not fit, then no answer ✗

Tokens: openai/gpt-oss-120b 15151, qwen/qwen3.8-27b 7781. Working time: create 200s, play 239s, learn 1s. Checker: PASS.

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

- No lesson was changed.
- Rejected by code (evidence is missing or names unknown words): add : "For clues about topics that are not the solver's own topic, use headline sources and keep the clue style direct rather than medium or body‑based." | should be easier: non‑own topic clues | evidence: sports_fan solved 2/5 when clues were headline‑direct (3D,6A) but missed all medium‑body clues (4A)., entertainment_fan solved 2/8 with only headline‑direct clues (3D,6A) succeeding; medium‑body clues (4A) failed., current_affairs_fan solved 3/8, all successes came from headline‑direct clues (1A,3D,6A). | Solvers consistently succeed on headline‑direct clues for other topics, while medium‑body clues yield no correct answers, indicating difficulty.
- Rejected by code (evidence is missing or names unknown words): add : "When using oblique clue style, ensure the answer appears in the headline rather than only in the article body." | should be easier: oblique clues | evidence: Both solved oblique clues (3D,5D) were headline‑based; no solved oblique clues came from body text., All unsolved oblique attempts involved body‑only sources. | Oblique clues are only effective when the answer is present in the headline, so limiting them to headline sources improves solve rates.

Lessons now:

- none

## round-2: news of 2026-12-09, creator v1


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | HANDEL | Composer whose Easter-premiered oratorio rivals modern pop staples | entertainment | oblique | headline |
| 1D | HEAVY | Descriptor of the period bleeding that drove thousands of Australian admissions | current_affairs | oblique | headline |
| 2D | DUNESDAY | Downey’s coined double-feature name for two sci-fi releases | entertainment | oblique | headline |
| 3D | ENGLAND | Team that had to revise strategy after a warm-up collapse in South Africa | sports | medium | headline |
| 4A | AACTA | Australian screen academy announces its 2027 contenders | entertainment | medium | headline |
| 5D | CUMMINS | Australian captain who faced a mixed reception before the Perth Test | sports | direct | headline |
| 6A | AFD | German party that Farage claims the UK Labour leader should engage with | current_affairs | medium | headline |
| 7A | ERIKSEN | Denmark veteran who said goodbye to football | sports | oblique | headline |

Predicted at 2026-12-31T11:22:50Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 4.0 | 33% | 5 | yes | yes |
| entertainment_fan | 3.84 | 29% | 5 | yes | no |
| current_affairs_fan | 3.82 | 29% | 5 | yes | no |

Attempts in order:

- sports_fan: 1A HANDEL ✓, 7A ERIKSEN ✓, 5D CUMMINS ✓, 6A AFD ✓, 1D HEAVY ✓, 2D DOUBLE did not fit, then no answer ✗, 3D RETHINKS did not fit, then RETHINK ✗, 4A ACTRA did not fit, then no answer ✗
- entertainment_fan: 1A HANDEL ✓, 6A AFD ✓, 7A ERIKSEN ✓, 5D CUMMINS ✓, 1D HEAVY ✓, 2D DOUBLE did not fit, then no answer ✗, 3D RETHINK did not fit, then no answer ✗, 4A AECTA ✗
- current_affairs_fan: 6A AFD ✓, 1A HANDEL ✓, 1D MENSTRUAL did not fit, then no answer ✗, 7A ERIKSEN ✓, 5D CUMMINS ✓, 2D SCIFI did not fit, then no answer ✗, 4A ACTAS did not fit, then NOMIN ✗, 3D ENGLAND ✓

Tokens: openai/gpt-oss-120b 1766, qwen/qwen3.8-27b 0. Working time: create 8s, play 586s, learn 1s. Checker: PASS.

State v1 → v2

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 2/5 | 3/6 | 46% | 50% |
| own, headline, medium | 0/0 | 1/3 | 50% | 44% |
| own, headline, oblique | 1/1 | 3/5 | 57% | 55% |
| other, headline, direct | 2/10 | 4/12 | 28% | 40% |
| other, headline, medium | 0/0 | 3/6 | 40% | 51% |
| other, headline, oblique | 2/2 | 8/10 | 55% | 70% |

Reflection: ok

- No lesson was changed.
- Rejected by code (it touches something lessons may not change: 'solvers'): add : "For words that solvers will see only in headlines, use direct or medium‑style clues rather than oblique ones." | should be easier: clue style selection for non‑own‑topic entries | evidence: 2D, 3D | Both 2D and 3D were oblique headline clues and all three solvers failed to answer them, indicating excessive difficulty when only headline context is available.
- Rejected by code (there is no such lesson): revise L1: "When writing oblique clues, ensure the wordplay relies on common, widely known references rather than niche or newly coined terms." | should be easier: oblique clue construction | evidence: 2D, 3D, 4A | Failures on 2D (DOUBLE), 3D (RETHINK) and 4A (ACTRA) show that solvers struggled with obscure or invented phrasing; clearer, more familiar references would improve solve rates.

Lessons now:

- none
