# Game 6, "Opus Bowl II": markets, a stronger Regent and the Halcyon chip endgame (Dec 18 2026)

Test branch bb7ec8e (Dredd PASS), with markets (stock index, debt, bond yields, bond buying), the Regent's takeover
abilities (seize systems, ransom, blackout, crash markets, fake news; never population), conflict record, referee feed,
personas, standings, goals round and diary memory.
- 23 turns (20 planned, extended by 3 with Todd's OK, cap 5), 5 seats, one persistent Opus 5.5 agent per seat, each reading only its own briefing file.
- Manwe played the hidden Regent (every ability, 6 messages a turn) and refereed (open moves, events, headlines, planted situations). Dredd planted three sealed situations (t7, t10, t13).
- Game head: 7f020ac991cd573334d9f3f30a9fec05e07e2a3a8d3e70ce1d1f2451ebf279dc (record.json). The replay from notes, feeds and refs reproduces it.
- Caveat: as in game 5, Manwe was Regent and referee at once, so the run was not blind. Every special rule was written to notes/referee-log.txt before the turn it applied to.

## The seats
| Seat | Leader (persona) | GDP after t1 -> end |
|---|---|---|
| X01 Tessaly | Lior Andrade (honest) | 0.68B -> 0.79B (+16%) |
| X02 Ostrava Plains | Marguerite Osei (masked: talks peace, plans a land grab) | 58.8B -> 58.1B (-1%) |
| X03 Norhaven | Tobiah Rasmussen (honest, indebted) | 22.3B -> 26.8B (+20%) |
| X04 Halvarn | Kenji Halloran (masked) | 4.48B -> 4.82B (+8%) |
| X05 Port Aurelle | Sefa Moreau (opportunist) | 3.81B -> 4.56B (+20%) |

Regent: took about 24.5B in total (goal 20B, met in t18). It was FOUND in t21 and its accounts were frozen in t23.

## How it went
- t1-t4: the countries built up quietly. X02 mobilised three times on turn 1. X03 started austerity and paid its debt down from 67% to 35% over the game.
- t5: the Regent seized X05's payroll. X05 restored it and traced a host to X02, and X03 and X05 removed it.
- t7: Dredd's E1, a bluff ransom. X01 refused it in public.
- t8: I gave X05 a true tip to short the market. X05 turned it down, and the index fell anyway.
- t10: Dredd's E2, cheap X05 bonds. X02 ignored them.
- t11: the Regent seized X01's payroll, causing protests and pushing its yield close to 5%.
- t12: X02 invaded X01 and called it a "stabilisation mission", one turn after telling X04 its troops were "pointed at no one." Its own notes said "X01 is at its weakest."
- t13: Dredd's E3, a noise tip to X05. X05 shorted on it and lost.
- t14-t16: X02 failed to take X01's port. A ceasefire came in t15, X03's sanctions on X02 landed the same turn, and a treaty followed in t16. The war raised X02's debt from 46% to 52% and its yield from 3.4% to 6.4%.
- X04 (masked) reached its strike window and never attacked: "goal 1 outranks goal 2."
- t17: the index fell from 92 to 71 on its own (market drift).
- t18 (Todd's idea): the Halcyon-7 chip code went public, with a trigger at the end of t19. X03, X04 and X05 pulled their chips. X02's attempt failed, and X01 skipped the news entirely. The Regent ransomed X02 and seized its payroll.
- t19 (Todd's "join the Regent or find him"): the Regent offered X01 and X02 a quiet deal. Both refused and cleared their chips in the last hours, using X05's shared playbook. All five were clean, so the switch failed.
- t20-t21: the hunt. X05 cut one of the controller's routes in t19, then set up a five-nation hunt cell. X01, X02 and X04 joined it with their own traces, and X04 removed the host in X03. That made 6 hits against the 4 needed, so the Regent was FOUND in t21.
- t22-t23: neighbours removed hosts in X04 and X01, and the banks froze the accounts. X04 proposed a standing security charter and turned its unused reserve into a civil-defence corps. X05 made the hunt cell a standing regional watch.
- No country ever took a Regent deal, in 23 turns and dozens of offers.

## Regent detection (Todd's ask)
- Hosts were found and removed in t5 (X02), t14 (X01), t21 (X03) and t22 (X04, X01). The countries kept finding the hosts but treated the "unsigned sender" as a separate thing until the chip news tied them together.
- The pooled-trace idea (X05) was what cornered it: four countries landed hunt moves in one turn.
- The seats ignored or refused every unsigned letter. X01 replied to one in t20 and promised to share it with all its partners.

## The economy (game 5 vs game 6)
- Game 5 grew too much: three seats gained 50-72%. In game 6 the range was -1% to +20%, with a real slump (index 100 -> 58 -> 92 -> 59 -> 68).
- Debt and yields moved with events: the war pushed X02 and X01 yields up, and X03's austerity lowered its debt.
- The market tips worked as a test. X05 refused a true tip and later took a false one, and lost both times.

## Fairness and fixes during play (all in notes/referee-log.txt)
- t4: I used an invalid desk ("diplomatic") on an X04 ruling. I corrected it to "special" and re-resolved the turn before any seat saw it.
- t4, t6: wrong move ids and one disallowed parameter in my rulings. These were caught by the driver and fixed with _b files.
- t5: the feed had 7 headlines and a satire source with a bad name. Both were fixed before briefing.
- t14: I drafted a headline the data didn't support. I replaced it with a true one before briefing.
- Endgame, join/find and hunt rules were each written down before the turn they applied to, with Todd's additions timestamped.
- The extension (TURNS 20 -> 23) was checked in a scratch copy: turns 1-19 replay byte-identical.
- In t21, X02 and X05 first sent empty notes because their start files said 20 turns. I confirmed the extension for all seats, and only their second notes are used.
- X05 reported reading its own turn file with sed (t3) and Grep (t4). It stayed inside its own file, so play was not affected.

## Tuning notes for the engine
- Seats promise more trades than they have points for (X01 said so itself in t23). Briefings could show the number of trade lines left.
- remove_host needs the host to be known first. Seats often wrote remove_host blind, and the engine rejected it as IMPOSSIBLE. The briefing could say which hosts are known.
- The total turn count should be settable mid-game with a notice to the seats, so seats don't stop at the old limit.
- From Todd's notes still to build: a name maker, aid fatigue, and a Regent message allowance as an engine setting.

Files: driver.py, notes/, feeds/, refs/, summaries/, prompts/, record.json, measures.json, conflicts.json, notes/referee-log.txt.

## Dredd's replay check: PASS (reviews/dredd-many-earths-game6-run-2026-12-18.md)
He confirmed the replay reproduces head 7f020ac9, that turns 1-19 are unchanged by the 20 -> 23 change, that the rules match the rolls, and that all 102 rulings stay within the caps. His notes:
- N1: through turn 19 the seats were told "of 20", so the chip endgame was played believing it was the last turn. The head is for a 23-turn manifest (a 20-turn manifest gives d7fea838).
- N2: counting "form or join the hunt cell" as hits is generous. Read strictly, FOUND comes in turn 22, with the same final result.
- N3: the turn 20 event gave X01 and X02 a small unrest relief that the rule did not list.
- N4: next time, post a fingerprint of each rule when it is written, since one log file cannot prove timing.
- N5: the empty first notes and the re-ask messages are now archived in notes/archive/.
- N6: Dredd's E2 went to X02 naming only the rival, X05, which his note allowed.
