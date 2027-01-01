# Improvement log

Written by code. Do not edit.

- Days: 2026-12-14, 2026-12-15, 2026-12-16, 2026-12-17, 2026-12-18
- Commit: e29352ec7e33071cd68d9d609d06629f92b44b94
- Player hash: b884149c2239433c816af70b94a940902b6c2b0d201a2993db5c32d95f04de2e
- Finished: 2027-01-01T10:26:00Z
- Session 1: 2026-12-31T11:54:31Z to 2026-12-31T12:19:15Z, stopped by a person
- Session 2: 2026-12-31T14:19:50Z to 2026-12-31T14:37:31Z, paused: free limit on openai/gpt-oss-120b: the next call has to wait 1077 minutes. Run the same command later; finished calls come from the cache.
- Session 3: 2027-01-01T10:25:59Z to 2027-01-01T10:26:00Z, finished

Predicted words are the learned solve rates added up. They do not allow for giving up early.

## round-1: news of 2026-12-14, creator v0


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | SERKIS | Actor-director who returns as Gollum in the upcoming hunt trailer | entertainment | oblique | body |
| 2D | INFANTINO | President whose World Cup sell-off scheme sparked the council-document saga | sports | direct | body |
| 3D | WATER | What the South African minister said she lacked in her village | current_affairs | medium | headline |
| 4D | LIBERTY | Iconic New York monument featured in the opening of the feel-good movie’s credits | entertainment | oblique | body |
| 5A | FIFA | Governing body that released controversial World Cup sell-off papers | sports | direct | headline |
| 6D | NACC | Agency watchdog’s report on the corrupt conduct case | current_affairs | direct | headline |
| 7A | ALBANESE | Australian prime minister urging the Russian president to stop the conflict | current_affairs | direct | headline |
| 8A | CARDIFF | Welsh capital where the Joshua-Fury bout drew a hostile crowd | sports | direct | body |

Predicted at 2026-12-31T11:58:00Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 4.0 | 33% | 5 | yes | no |
| entertainment_fan | 4.0 | 33% | 5 | yes | no |
| current_affairs_fan | 4.0 | 33% | 5 | yes | no |

Attempts in order:

- sports_fan: 8A CARDIFF ✓, 7A ALBANESE ✓, 6D ITIA did not fit, then no answer ✗, 5A FIFA ✓, 4D TIMESQUARE did not fit, then no answer ✗, 3D WATER ✓, 1A ANJELICAVILA did not fit, then no answer ✗, 2D INFANTINO ✓
- entertainment_fan: 4D LIBERTY ✓, 7A ALBANESE ✓, 8A CARDIFF ✓, 1A ANDYSERKIS did not fit, then no answer ✗, 5A FIFA ✓, 6D ASIC did not fit, then no answer ✗, 3D WATER ✓, 2D SEPPBLATTER did not fit, then no answer ✗
- current_affairs_fan: 3D WATER ✓, 7A ALBANESE ✓, 1A ANDREW ✗, 8A CARDIFF ✓, 5A FIFA ✓, 6D NACC ✓, 4D TIMES did not fit, then no answer ✗, 2D SEINFELD did not fit, then no answer ✗

Tokens: openai/gpt-oss-120b 16638, qwen/qwen3.8-27b 7450. Working time: create 209s, play 252s, learn 1s. Checker: PASS.

State v0 → v1

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 0/0 | 3/3 | 50% | 82% |
| own, headline, medium | 0/0 | 1/1 | 50% | 76% |
| own, body, direct | 0/0 | 2/2 | 50% | 71% |
| own, body, oblique | 0/0 | 1/2 | 50% | 58% |
| other, headline, direct | 0/0 | 4/6 | 50% | 65% |
| other, headline, medium | 0/0 | 2/2 | 50% | 72% |
| other, body, direct | 0/0 | 2/4 | 50% | 42% |
| other, body, oblique | 0/0 | 0/4 | 50% | 22% |

Reflection: ok

- Accepted: add L1: "When an answer is only in the article body, write the clue in a direct style rather than an oblique one." | should be easier: body entries | evidence: 1A, 4D | Both solvers missed body‑oblique clues (SERKIS and LIBERTY) but succeeded on body‑direct clues, showing oblique body clues are too difficult.

Lessons now:

- L1 (easier): When an answer is only in the article body, write the clue in a direct style rather than an oblique one. [round 1: 1A; round 1: 4D]

## round-2: news of 2026-12-15, creator v1


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | SHOCK | The biggest surprise of the 2027 PDC world championships, according to the article | sports | medium | headline |
| 2D | HUNT | Qualifier who pulled off the biggest upset of the 2027 PDC world championships | sports | direct | headline |
| 3D | CHERKI | Young City forward who single-handedly dismantled Bradford in the Carabao Cup | sports | direct | headline |
| 4D | OLYMPICS | Global sporting event Clare Balding has previously presented | entertainment | direct | headline |
| 5A | PALIN | Python who lamented a loss of humour on Radio 4 | entertainment | medium | body |
| 6A | TRUMP | Former US president who said AI limits would hurt ‘brilliant geniuses’ | current_affairs | direct | headline |
| 7A | HOLIDAY | Rom-com that sparked a real-life Christmas-time home exchange | entertainment | medium | headline |
| 8A | DOGS | Sniffers that police bring to music events, according to the report | current_affairs | direct | headline |

Predicted at 2026-12-31T12:05:44Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 5.43 | 57% | 4 | no | no |
| entertainment_fan | 5.51 | 56% | 6 | yes | no |
| current_affairs_fan | 5.4 | 57% | 4 | no | no |

Attempts in order:

- sports_fan: 1A HUNT did not fit, then no answer ✗, 2D JOEHUNT did not fit, then HUNT ✓, 3D CHERKI ✓, 8A DOGS ✓, 4D WORLD did not fit, then no answer ✗, 5A CLEESE did not fit, then CREEK ✗, 6A TRUMP ✓, 7A no answer ✗
- entertainment_fan: 1A HUNT did not fit, then no answer ✗, 2D HUNT ✓, 3D CHERKI ✓, 4D OLYMPICS ✓, 5A PALIN ✓, 7A THEHOLIDAY did not fit, then no answer ✗, 6A TRUMP ✓, 8A DOGS ✓
- current_affairs_fan: 6A TRUMP ✓, 2D HUNT ✓, 3D RASHID ✗, 1A HUNT did not fit, then no answer ✗, 8A DOGS ✓, 5A CLEESE did not fit, then no answer ✗, 4D OLYMPICS ✓, 7A SWAPITOUT did not fit, then no answer ✗

Tokens: openai/gpt-oss-120b 17773, qwen/qwen3.8-27b 7189. Working time: create 211s, play 299s, learn 2s. Checker: PASS.

State v1 → v2

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 3/3 | 8/8 | 82% | 86% |
| own, headline, medium | 1/1 | 1/3 | 76% | 56% |
| own, body, medium | 0/0 | 1/1 | 61% | 69% |
| other, headline, direct | 4/6 | 12/16 | 65% | 70% |
| other, headline, medium | 2/2 | 2/6 | 72% | 46% |
| other, body, medium | 0/0 | 0/2 | 37% | 25% |

Reflection: ok

- No lesson was changed.
- Rejected by code (the evidence does not support 'easier': its words were solved 4 and missed 2 times, but must be missed more often than solved): revise L1: "When an answer appears only in the article body, write the clue in a direct style (avoid medium or oblique)." | should be easier: body clues | evidence: 5A, 6A | Body‑only answers with non‑direct styles caused misses; making them direct improves solve rates.
- Rejected by code (the evidence does not support 'easier': its words were solved 10 and missed 5 times, but must be missed more often than solved): add : "For answers that appear only in headlines, use a direct clue style rather than medium or oblique." | should be easier: headline clues | evidence: 1A, 2D, 3D, 4D, 8A | Medium headline clues had low success (2/6); direct style should raise solve counts.

Lessons now:

- L1 (easier): When an answer is only in the article body, write the clue in a direct style rather than an oblique one. [round 1: 1A; round 1: 4D]

## round-3: news of 2026-12-16, creator v2


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1D | TIMBER | Palace defender whose strike booked a place in the last four | sports | direct | headline |
| 2D | DELPHICA | Secretive right-wing society that described itself as a living counter-revolution | current_affairs | oblique | body |
| 3D | STAN | Actor playing the Ukrainian president in the upcoming film | entertainment | direct | headline |
| 4A | PENIS | Word in a worm’s nickname that also names a body part | current_affairs | direct | headline |
| 5A | EAT | Verb that opens a headline about a cumbia-keyboard showdown | entertainment | medium | headline |
| 6A | BBC | Broadcaster that partnered on the investigation into the co-owner’s conduct | sports | direct | headline |
| 7A | CHARITIES | Associated organisations that clubs hope to profit from, according to the report | sports | direct | headline |
| 8A | SULLIVAN | West Ham co-owner accused in the latest allegations | sports | direct | headline |

Predicted at 2026-12-31T12:13:20Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 5.52 | 63% | 3 | no | yes |
| entertainment_fan | 5.15 | 57% | 4 | no | no |
| current_affairs_fan | 5.45 | 56% | 5 | yes | no |

Attempts in order:

- sports_fan: 1D TIMBER ✓, 7A CHARITIES ✓, 2D THUGS did not fit, then AOCIA ✗, 3D ZELDA did not fit, then no answer ✗, 4A PENIS ✓, 5A START did not fit, then no answer ✗, 6A TIMES did not fit, then no answer ✗, 8A DAVIDSULLIVAN did not fit, then no answer ✗
- entertainment_fan: 1D TIMBER ✓, 2D THIRDREICH did not fit, then no answer ✗, 3D STAN ✓, 4A PENIS ✓, 5A STARTS did not fit, then no answer ✗, 6A SKYNEWS did not fit, then ITV ✗, 7A CHARITIES ✓, 8A no answer ✗
- current_affairs_fan: 4A PENIS ✓, 1D TIMBER ✓, 2D DELPHICA ✓, 3D ZELDA did not fit, then no answer ✗, 5A OPENED did not fit, then no answer ✗, 8A SULLIVAN ✓, 6A SKY did not fit, then no answer ✗, 7A CHARITIES ✓

Tokens: openai/gpt-oss-120b 16611, qwen/qwen3.8-27b 6785. Working time: create 155s, play 361s, learn 2s. Checker: PASS.

State v2 → v3

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 8/8 | 12/14 | 86% | 79% |
| own, headline, medium | 1/3 | 1/4 | 56% | 48% |
| own, body, oblique | 1/2 | 2/3 | 61% | 67% |
| other, headline, direct | 12/16 | 19/28 | 70% | 66% |
| other, headline, medium | 2/6 | 2/8 | 46% | 38% |
| other, body, oblique | 0/4 | 0/6 | 20% | 16% |

Reflection: ok

- No lesson was changed.
- Rejected by code (it mentions a name from that day's news: clue): add : "For clues drawn from article bodies, use only direct clue style; avoid medium and oblique styles." | should be easier: body clues | evidence: 2D, 5A, 6A | Body entries with direct style were solved perfectly (2/2), while medium and oblique body clues had low success (1/1 and 2/3), showing direct style aids solvers.
- Rejected by code (it mentions a name from that day's news: clue): revise L1: "When an answer appears only in the article body, write the clue in a direct style rather than an oblique one." | should be easier: body clues | evidence: 2D, 5A, 6A | The original lesson already improves body clues, but data shows medium body clues also succeed; clarifying that only direct style should be used eliminates the few failing medium/oblique attempts.

Lessons now:

- L1 (easier): When an answer is only in the article body, write the clue in a direct style rather than an oblique one. [round 1: 1A; round 1: 4D]

## round-4: news of 2026-12-17, creator v3


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | BRISBANE | City where the locked house sits, north of the Queensland capital | current_affairs | direct | headline |
| 2D | RFU | Governing body that secured extra concert licences for Twickenham | sports | direct | headline |
| 3A | MUSEVENI | Ugandan president whose son urged scrapping the anti-homosexuality act | current_affairs | direct | headline |
| 4D | EVERTON | Dominant Premier League side that beat Fleetwood to reach the Carabao Cup semi-finals | sports | direct | headline |
| 5D | IMAX | Format that broke box-office records for splashy spectacle | entertainment | oblique | body |
| 6A | BURNHAM | Manchester mayor whose plan targets the upper chamber | current_affairs | direct | headline |
| 6D | BBC | Public broadcaster facing a half-billion-pound savings push | current_affairs | oblique | headline |
| 7A | NUSA | Norwegian winger whose January transfer to Arsenal was thwarted by Leipzig | sports | direct | headline |

Predicted at 2026-12-31T14:23:42Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 5.05 | 57% | 6 | yes | no |
| entertainment_fan | 5.16 | 54% | 6 | yes | no |
| current_affairs_fan | 5.13 | 58% | 8 | no | no |

Attempts in order:

- sports_fan: 7A NUSA ✓, 4D EVERTON ✓, 1A BRISBANE ✓, 2D RFU ✓, 3A MUSEVENI ✓, 6D BBC ✓, 5D SPECTACLE did not fit, then no answer ✗, 6A no answer ✗
- entertainment_fan: 7A NUSA ✓, 4D EVERTON ✓, 6D BBC ✓, 5D IMAX ✓, 2D RFU ✓, 6A BARNESM ✗, 3A YOWEERE did not fit, then no answer ✗, 1A BRISBANE ✓
- current_affairs_fan: 7A NUSA ✓, 1A BRISBANE ✓, 2D RFU ✓, 3A MUSEVENI ✓, 6A BURNHAM ✓, 4D EVERTON ✓, 6D BBC ✓, 5D IMAX ✓

Tokens: openai/gpt-oss-120b 16685, qwen/qwen3.8-27b 7084. Working time: create 225s, play 359s, learn 1s. Checker: PASS.

State v3 → v4

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 12/14 | 18/20 | 79% | 85% |
| own, headline, oblique | 0/0 | 1/1 | 63% | 73% |
| own, body, oblique | 2/3 | 3/4 | 67% | 71% |
| other, headline, direct | 19/28 | 28/40 | 66% | 69% |
| other, headline, oblique | 0/0 | 2/2 | 55% | 69% |
| other, body, oblique | 0/6 | 1/8 | 16% | 21% |

Reflection: ok

- No lesson was changed.
- Rejected by code (the evidence does not support 'easier': its words were solved 8 and missed 1 times, but must be missed more often than solved): revise L1: "When an answer appears only in the article body, always write the clue in a direct style." | should be easier: body clues | evidence: 5D, 6D, 7A | Body‑only answers had very low solve rates with oblique clues (1/8 overall), while direct body clues were solved consistently; making all body clues direct should raise success.

Lessons now:

- L1 (easier): When an answer is only in the article body, write the clue in a direct style rather than an oblique one. [round 1: 1A; round 1: 4D]

## round-5: news of 2026-12-18, creator v4


| Word | Answer | Clue | Topic | Style | Found in |
|---|---|---|---|---|---|
| 1A | CUSHING | Former Manchester City coach now steering Arsenal Women | sports | direct | headline |
| 2D | SHEIN | Chinese online retailer named in the investigation of unpaid UK warehouse staff | current_affairs | medium | body |
| 3D | HASTINGS | Centenary host city of the world’s oldest chess festival | sports | direct | headline |
| 4A | ARTETA | Arsenal boss who defended his former Tottenham colleague’s United chances | sports | oblique | headline |
| 5D | FITZROY | Island where a juvenile saltwater crocodile bit a swimmer | current_affairs | direct | headline |
| 6A | FIFA | Governing body that handed Netflix its US World Cup packages | sports | direct | body |
| 7A | CYBER | Descriptor for the weekly wave of attacks on UK personal data | current_affairs | direct | headline |
| 8A | STRICTLY | BBC dance show nearing its final episode with a controversial trio | entertainment | direct | headline |

Predicted at 2026-12-31T14:33:09Z, before any game:

| Persona | Predicted words | Chance of 5 or 6 | Real words | On target | Gave up |
|---|---|---|---|---|---|
| sports_fan | 5.5 | 59% | 7 | no | no |
| entertainment_fan | 4.94 | 54% | 7 | no | no |
| current_affairs_fan | 5.58 | 57% | 6 | yes | no |

Attempts in order:

- sports_fan: 6A FIFA ✓, 3D HASTINGS ✓, 4A ARTEETA did not fit, then ARTETA ✓, 5D FITZROY ✓, 7A CYBER ✓, 1A CUSHING ✓, 2D SHEINUS did not fit, then SHEIN ✓, 8A SKYDANCY ✗
- entertainment_fan: 1A CUSHING ✓, 2D SHEIN ✓, 3D HASTINGS ✓, 4A ARTETA ✓, 5D FITZROY ✓, 6A NETFLIX did not fit, then no answer ✗, 7A CYBER ✓, 8A STRICTLY ✓
- current_affairs_fan: 5D FITZROY ✓, 1A CUSHING ✓, 2D SHEIN ✓, 6A NFLPA did not fit, then FAOCC ✗, 3D HASTINGS ✓, 4A ARTETA ✓, 7A CYBER ✓, 8A SHOWBIZ did not fit, then no answer ✗

Tokens: openai/gpt-oss-120b 16664, qwen/qwen3.8-27b 7030. Working time: create 206s, play 262s, learn 1s. Checker: PASS.

State v4 → v5

Solve-rate table changes:

| Word type | Solved/tried before | Solved/tried after | Rate before | Rate after |
|---|---|---|---|---|
| own, headline, direct | 18/20 | 23/25 | 85% | 88% |
| own, headline, oblique | 1/1 | 2/2 | 73% | 78% |
| own, body, direct | 2/2 | 3/3 | 76% | 81% |
| own, body, medium | 1/1 | 2/2 | 73% | 78% |
| other, headline, direct | 28/40 | 36/50 | 69% | 71% |
| other, headline, oblique | 2/2 | 4/4 | 69% | 77% |
| other, body, direct | 2/4 | 2/6 | 40% | 35% |
| other, body, medium | 0/2 | 2/4 | 25% | 42% |

Reflection: ok

- No lesson was changed.
- Rejected by code (the evidence does not support 'easier': its words were solved 20 and missed 4 times, but must be missed more often than solved): add : "When the clue is for a headline source, prefer a direct style over a medium‑style clue." | should be easier: headline clues | evidence: 1A, 2D, 3D, 4A, 5D, 6A, 7A, 8A | Medium‑style headline clues had low solve rates (own headline medium 1/4, other headline medium 2/8), while direct headline clues were solved far more often.

Lessons now:

- L1 (easier): When an answer is only in the article body, write the clue in a direct style rather than an oblique one. [round 1: 1A; round 1: 4D]
