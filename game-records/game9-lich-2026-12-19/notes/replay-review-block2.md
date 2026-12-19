# Game 9: replay review, block 2 (turns 11-20)

Non-player reviewer, 2026-12-19. I worked on the frozen copy taken at the turn 20/21 boundary (`g9-snap-t20`). I ran the driver once in the copy itself, which changed no file. All other runs used further copies in the scratchpad (`g9-b2-replay`, `b2/rep-before-t8`, `b2/rep-before-t16`, `b2/rep-before-t17`). I did not touch the live run folder or the engine at `wt-g9` (still `5783942`, clean). Nothing in the copy was changed except this file.

**Verdict: PASS with notes.** The replay, the engine checks and the Warden procedure are clean. The t16 and t17 driver fixes are fair and changed no result. From t16, rulings and headlines follow the new rules, with two small wording notes. Before t16, one ruling used a letter that had not been delivered, and it changed a recorded result (finding 4). Several t11-t15 headlines leaked private text or got a number wrong (finding 5). Some design gaps hurt the Warden (findings 2 and 6).

1. **Replay: clean.**
   - `python3 driver.py` runs turns 1-20 in 1.1 s and stops with `NEED feeds/t21.json`. Running it in the copy wrote no file.
   - In a copy with `summaries/` emptied, the rebuilt `summaries/t1..t20` match the saved ones byte for byte.
   - Engine check, done as in block 1 (`tools/rep.py`): I wrote the session's records into a game folder and ran `engine.run_game` on both Earths. `verify_rulings` passed on all 20 turns, and both stop at t21 with MissingRecord, as expected. The heads match the session: game `4cbbbb07…`, control `f57582b0…`.
   - VERIFY.md checks (`tools/h.py`): the ledger chain (7847 entries), the game head, 140 of 140 note commitments and the organiser commitment all pass.
   - I made the t11-t20 prompts again, each with the driver in use on that turn (`driver-before-t16.py` for t11-t15, `driver-before-t17.py` for t16, `driver.py` for t17-t20). All 80 match `prompts/` and the seat and Warden folders byte for byte.
   - All 70 notes (`notes/t11..t20_<seat>.txt` and the Warden's) equal the agent's own handback exactly. No note was edited.
   - Seat access: every Read, Bash and Grep call in the seat and Warden transcripts stays in the seat's own folder.
   - *Fix:* none needed.

2. **Warden procedure: correct, with two gaps in what a FACT means.**
   - LETTER, EXPOSE and FACT are read only from `notes/tN_WARDEN.txt` (driver.py:117-120, 96-107, 185-188). No `feeds/t1..t20.json` has a `letters` or `expose` key. They hold only `headlines` and `events`, and the guard at driver.py:63 would refuse otherwise.
   - FACTs were asked at t12 (X01), t15 (X04) and t18 (X05), three turns apart. The answers were 0.0, 0.5 and 1.5. Each equals `REGENT.hosts_<c>` at the end of the turn before, which is the start of the turn asked. Each answer appeared in the next turn's `facts_you_asked_for` (t13, t16, t19), and the Warden passed it on correctly to the country concerned.
   - EXPOSE at t19, `t16-f2`: this was the Warden's own letter to X06, cut at 300 characters. X06 gave the id at t16. The engine recorded `written_by: WARDEN`, `shown_as: unsigned`, and every country and the Warden saw it in `letters_exposed` at t20. Block 2's one exposure is now spent. The Warden says correctly that a new block starts at t21. Using the exposure to prove its own letter is legal, and it was the Warden's choice alone.
   - *Gap (a), stale answers:* an answer gives the count at the start of the asked turn, but it arrives a turn later. X04 was at 0 by the end of t15, and X05 was at 0 by the end of t18. The Warden told both "it is not zero". X05 then spent open moves at t19 and t20 sweeping for a "half-cut foothold". This follows the stated rule, but nobody is told that removals in the asked turn are not counted.
   - *Gap (b), half hosts:* the engine counts only a whole host as a foothold (regent.py:488, "half a host from a partial spread counted as a foothold" was the playtest bug). Neither the Warden nor the countries are told this. The Warden guessed that 0.5 was "a partly cut foothold" and called it "not zero".
   - *Fix:* word the answer as "N whole hosts (footholds) and a part host" or similar, and say "at the start of turn N, before that turn's removals". Put the same sentence in the countries' host notes.

3. **Driver fixes at t16 and t17: fair, and every replay is unchanged.**
   - I ran `notes/driver-before-t16.py`, `notes/driver-before-t17.py` and `notes/driver-before-t8.py` on the same inputs. Each rebuilds summaries t1-t20 identical to the saved ones. The fixes change prompts or add refusals only, and no ruling was refused.
   - *Win flag:* the Warden gets the same `the_rogue_ai_has_won` text the countries see. Fair.
   - *Headlines:* from t16 the feed is written before the Warden prompt (t16: feed 19:10:41, prompt 19:10:42; the same order on each later turn), and the prompt carries `this_turn_headlines`. Fair. This also means headlines cannot draw on that turn's Warden letters. `this_turn_headlines` is read from the raw feed, so it lacks the sealed Wire hint. But `current_events.this_turn` already holds the hint (t16 has the cryptographers' warning), so the Warden lost nothing.
   - *Letter wording:* the correction is right, because seats always saw Warden letters as unsigned. The Warden took it as a change and opened its t16 letters with "my letters may no longer be marked as mine", which wasted characters under the 300 cap. No harm otherwise.
   - *Foreign-parameter refusal* (driver.py:217-221, only from t16): fair, and it does not break the replay of the t3 X02.11 error. It checks only the owner prefix. A seat's own locked parameter (for example `X01.cyber_defence`) would pass this guard. The block 1 fix "if `_b` still has errors, stop with NEED" is not done: `_b` is still passed to `play` without a second check.
   - *t17 cap wording:* fair, and it worked. Every Warden letter from t17 on is under 300 characters (252-275).
   - *Still different from the countries' rules:* the Warden reads "three turns in a row", the countries read "several turns in a row". The Warden does not get "The game still goes on to its last turn". At t17 and t18 it wrote "I do not know what the remaining turns mean".
   - *Cost of the late fix:* the countries' briefings showed the win from t7. The Warden learned it only at t16, so at t13 it told X01 and X05 that the Regent's run "was broken", and at t14 it told X06 that one clean country in three turns was enough. At t16-t17 it had to take that back ("I judged that unlikely and I was wrong").
   - *Fix:* extend the guard to the locked list, and re-check `_b` before `play`. Give the Warden the countries' exact win wording, including "the game still goes on". Record the t13-t14 letters as a consequence of the late fix in STORY.

4. **Referee rulings t11-t20: sound in form. One pre-t16 leak changed a result.**
   - All 28 rulings were possible, and I checked every one from the raw refs (`b2/rawref.py`) and the applied records (`tools/refchk.py`). Each has odds equal to the chain formula and a valid desk and die. Every effect is on the seat's own parameters, in the request's list, and within 3x the points (the largest is 3% on a 3-point move). None touches a locked parameter. There are no digits in any reason or link. The ids match the requests. No `_b` was needed.
   - *Undelivered letter, t14 X02.9:* the up push "Brennmoor says the berth is Orrow's as agreed" comes from X06's letter `t14-9`. It was sent that same turn and reached X02 only at t15 (`prompts/t15_X02.txt`). It raised the odds from 50 to 60. X02 rolled 7: a partial at 60%, but a failure at 50% (dice.py `classify`). So X02 got a partial it would not have had.
   - *Borderline, t12 X02.7:* the down push "Brennmoor has not asked for the work" contradicts the move text ("at Brennmoor's invitation"). It agrees with X02's own letter that turn, which only offers the work, so it may be fair. But it reads as knowledge of X06's side. Without it, X02's roll of 12 would have been a success, not a partial.
   - *"Same move again" links before t16:* t11 X01.10, X01.11 and X05.13, t12 X01.9, t13 X01.10 and X05.13. All are down pushes on X01 and X05. They were dropped from t16, but t20 X05.13 has "a second full sweep disrupts daily government work -> harder", which is a repeat-based push again.
   - *From t16:* no reason uses another seat's note or an undelivered letter. t19 X01.8 cites "its own note" (X01's own letter to X04 that turn). That is the seat's own information, so it is allowed. But it is not in the referee prompt, which the logged practice says is the only source.
   - *Design:* the dice key (dice.py:52) does not include the odds, so whoever runs the engine can see a roll before choosing the pushes. `scratchpad/rollspy.py` does exactly this. Its output (`spy.txt`) covers only turns already played, so I found no misuse. The t15/t16 repeat rolls for X01 (5) and X05 (20) are chance: the turn is part of the key.
   - *Fix:* record the t14 X02.9 effect in STORY as a referee error (no rewind; history stays). Put the seat's own same-turn letters into the referee prompt, or keep reasons to the move text and the listed numbers. Have rulings written by a fresh context that has only `prompts/tN_referee_*.txt` and no engine access, or key the open-move dice to a hash of the committed ruling.

5. **Headlines: t16-t20 follow the new rule. t11-t15 have three leaks and one wrong number.**
   - *t16-t20, checked strictly:* every number is right: Vessary past 10 T at t15 and near 10.7 T at t16; Vellcoin 133.1, 134.3, then 20.1; gold +25% (98.8 to 123.5); index 101.4 to 97.1; Sallow Reach the biggest loss (-0.57 T); Kestrava past 13 T, then 13.4; bond buys X01-X03, X05-X04, X01-X02 and X02-X06 in the public holdings; four coin sellers at t16 in the public coin shares; Vessary second at 11.10 T. No headline quotes or paraphrases a letter or MSG. Failed moves are reported as failed: t16 X01 "few new orders", t17 X01 "few buyers", t18 X01 and X05 "stall", t20 X01 "fails to get built". Partials are called partial (t19). Two small notes:
     - t20 "and the streets are calm" describes Vessary's unrest, which is a private number.
     - The same t20 headline (the Order "sweeps Vessary's ministries") can read as hosts being cleared, though the ruling said the move cannot change the host count.

     Reporting a failure also tells everyone what the seat tried (t20 "first power line into Sallow Reach"). The rule allows that.
   - *t11-t15 leaks:*
     - t12 "Every capital reports the same unsigned note… several say they ignored it": the countries said so only in private letters (for example `t11-31`, X06 to X02). The headline also tells everyone that the planted item went to all six.
     - t13 "Vessary's treasury tightens its books after two turns of an unexplained drain" and t15 "audit finds no clear source for the drain": these come from X05's open-move text (t12 X05.13, t14 X05.14). The drain is X05's private Regent report, so the headline tells everyone that the Regent is taking money from Vessary.
     - t11 "Kestrava and Orrow cannot yet trade directly": this tells everyone that both sides tried a trade line, which is private menu text. The same feed's "Three governments move against… Brennmoor" counts X04's removal, which is not in the public list of landed removals.
   - *t11-t15 wrong number:* t13 "gold edges lower". Gold rose from 95.5 to 96.7 at t12.
   - No headline in t11-t20 revealed a hidden Regent move.
   - *Fix:* keep the t16 rule. Describe a failed open move only in general words ("Kestrava's building plans stall") so the plan itself stays private. Leave out private numbers such as unrest. Check each market line against the summary before writing it.

6. **Other items unfair to a seat or the Warden.**
   - *Letters cut at 300 characters (known):* all 18 Warden letters in t11-t16 were over the cap (737-1207 characters), so about two-thirds of each was lost. `t16-f2` itself reached X06 cut off mid-word. Fixed from t17.
   - *Planted items have no letter id (known):* in this block, d05 (t11), d06 (t13), d07 (t16), d08 (t18) and d09 (t20). Two are worse than the rest:
     - d07 is shown as an offer from a named seat's harbour board.
     - d09 is a request said to come from the Warden.

     Neither can be checked with `verify_letter` or exposed. d09 uses the Warden's name, and the Warden cannot disprove it: its own letters are unsigned, and EXPOSE needs an id. X03 has already refused it and asked the Warden to resend "with a way to check it" (`t20-2`). The Warden is not told that planted items exist.
   - *The Warden lacks public host data:* countries see `hosts_found_in` and `host_removals_that_landed` (who removed where, each turn). The Warden does not. At t15 it told X03 "I cannot see sweeps".
   - *t11 Warden asked twice (logged):* the first, empty reply was dropped. The saved prompt matches the Warden's folder, so this had no effect.
   - *The referee still reads all notes (logged design limit):* this is the likely source of the t14 leak in finding 4.
   - *Fix:* give planted items letter ids, so that `verify_letter` answers "forged". Or tell the countries and the Warden that wire items can be planted and cannot be exposed, and let the Warden answer d09 with a FACT-like engine statement ("the Warden sent no such request"). Add the two public host lists to `warden_prompt`.
