# Game 9: replay review, block 3 (turns 21-30, headlines to t31)

Non-player reviewer, 2026-12-19. I worked on copies of the frozen snapshot `g9-snap-t30` in the scratchpad (`b3/replay`, `b3/regen`, `b3/gamedir`). I did not run anything in the snapshot itself, because the driver writes `prompts/t31_WARDEN.txt` when it stops. I did not touch the live run folder or the engine (`wt-g9` is still `5783942` and clean). This file is the only write in the snapshot. `driver.py` is unchanged since t20.

**Verdict: PASS with notes.** The replay, the engine checks and the Warden procedure are clean. The block 2 error came back once: at t29 a ruling used a letter X01 never received, and it changed a recorded result (finding 4). The t30 headline then published that letter's content (finding 5). There is also a new fairness gap: letters over 300 characters are dropped and the sender is never told (finding 6).

1. **Replay: clean.**
   - In a copy, `python3 driver.py` rebuilds t1-t30 and stops with `NEED notes/t31_WARDEN.txt`. Summaries t1-t30 match byte for byte. The rebuilt `prompts/t31_WARDEN.txt` matches the Warden's `turn31.txt`.
   - Engine checks (`run_game` and `verify_rulings`) pass on both Earths through t30, and both stop at t31 with MissingRecord. The heads match: game `323a30dc…`, control `8dd60e28…`.
   - VERIFY checks pass: ledger (11866 entries), game head, 210 of 210 note commitments, organiser commitment.
   - All 80 rebuilt t21-t30 prompts match `prompts/` and the seat and Warden folders byte for byte.
   - All 70 notes equal the agents' own handbacks.
   - *t24 note (X05 Grep):* X05's one Grep was on its own `turn24.txt` (pattern `for_you_only`), so there was no extra access. X03 also used Grep three times at t29-t30, on its own files only, and that was not logged. No seat or Warden call left its own folder.
   - *Fix:* none.

2. **Warden procedure: correct. The block 2 FACT gaps recur.**
   - FACTs: t21 X04 = 1.5, t24 X02 = 1.0, t27 X03 = 2.5, t30 X02 = 1.5, three turns apart. Each equals `REGENT.hosts_<c>` at the start of the turn asked. The t21-t27 answers appeared in the next turn's `facts_you_asked_for` (t22, t25, t28), and the Warden passed them on correctly. The t30 answer is in the rebuilt t31 prompt.
   - No `feeds/t1..t31.json` has `letters` or `expose`. The Warden made no EXPOSE in block 3. It spent the block hunting for an id for the planted d09 request, which has none (referee-log t21). So the block's one exposure went unused because of that design gap.
   - *Recurring gaps:*
     - The answers are a turn old: X02 was at 0 by the end of t24, but the Warden told it "Not zero".
     - Half hosts are still unexplained (2.5 and 1.5).
   - *Fix:* as in block 2. Word the answer as whole footholds at the start of the turn, and give planted items ids.

3. **Rulings t21-t30: 36 rulings, all sound in form.**
   - Every ruling has odds equal to the chain formula, effects on the seat's own parameters only, at most 3% on 2-3 points, no locked parameter, no digits, valid desks and dice, and matching ids. No `_b` was needed.
   - Delivery check for each reason that rests on another seat's words:
     - t21 X01.10 "turned down the last terms": X04's `t20-29`, delivered t21. OK.
     - t24-t26 X01 "accepted the terms in writing": X04's `t23-9`, delivered t24. OK.
     - t23 X01.9 "the merchant line failed to start": the public t23 headline. OK.
     - t27/t28 "Port Quill has not agreed" and t30 X02.9 "Vessary has not yet agreed": default states, not drawn from any letter. OK.
   - *Repeat-based links are back:* t22, t24 and t25 X05 have "a repeated full sweep disrupts daily government work -> harder".

4. **The t14-style error recurred: t29 X01.10.**
   - The strong_down link reads "Port Quill declined joint checks inside its border". The reason says "Port Quill has written that it declines joint checks".
   - That text is only in X03's t28 note (`MESSAGE X01: …I must decline joint checks inside my border…`). The engine dropped that letter because it is 307 characters, over the 300 cap. It is not in the t28 MSG list, and it is in no X01 prompt.
   - So the reason used a letter X01 never received. It cut the odds from 50 to 30. X01 rolled 14: a partial at 30%, but a success at 50%. This is a recorded result changed against X01.
   - It also shows the referee still reads the seats' notes, not only the referee prompt.
   - *Fix:* record it in STORY as a referee error (no rewind). Write rulings from `prompts/tN_referee_*.txt` alone, in a fresh context that has only that file (the known design item).

5. **Headlines t21-t31: numbers right, two leaks, one overstatement.**
   - Every GDP, debt, index, gold, oil and food figure checks against the summaries: for example Kestrava near 14, 14.5, 15, then past 16 trillion; Orrow past 10; Vessary past 12, then 14; Port Quill past 9 and then down at t29; index 95.97 "below ninety-six"; the index first over 100 since the crash at t27.
   - Failures are reported as failed or left out: t22, t23, t24, t25, t26, t27, t28 and t30. Partials are worded as partial.
   - *Leak, t30:* "stops short of the Port Quill border with no place agreed to connect" publishes the content of X03's dropped letter, through the t29 ruling.
   - *Leak, t21:* "keeps the streets calm" uses Vessary's unrest, a private number. This is the same note as t20.
   - *Overstated, t22:* "Vessary's caravans have a strong run": the t21 roll was a plain success (16 at 60%), not strong.
   - *Minor:* t27 "trace untraced firms" repeats X05's open-move text, the same pattern as block 2's "drain" headlines. t22/t23 name "stimulus", a menu action no one else can see.
   - *Fix:* as in block 2. Report failures in general words. No private numbers. Match "strong" to the roll.

6. **Other items unfair to a seat or the Warden.**
   - *Seat letters over 300 characters are dropped silently:*
     - t22: X04 accepted X01's power terms (311 characters). This letter never arrived. X01 learned of it only from X04's t23 letter, a turn late.
     - t28: X03 declined joint checks (307 characters). This is the letter behind finding 4.

     The t1 rules promise that text outside the format is "reported back to you as a line that was not understood". Neither sender's next briefing says so.
     - *Fix:* report rejected MESSAGE lines in the sender's next briefing, or cut the letter with "..." as feed letters are cut, rather than dropping it.
   - *Still open from block 2:*
     - Planted items have no letter id, and d09 uses the Warden's name.
     - The Warden lacks the public host lists.
     - The Warden's win wording differs from the countries'.
     - The dice key lacks the odds.
   - *Checked and correct:* the Warden told X02 "You cannot remove your own". The `remove_host` menu does exclude the seat's own country, so that was right.
