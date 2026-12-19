# Game 9: replay review, block 4 (turns 31-40, end of game)

Non-player reviewer, 2026-12-19. I worked on copies of the frozen snapshot `g9-snap-t40` in the scratchpad (`b4/replay`, `b4/pre34`, `b4/regenrun`, `b4/gamedir`). I did not touch the live run folder or the engine (`wt-g9` is still `5783942` and clean). This file is the only write in the snapshot.

**Verdict: PASS.** The full replay, the engine checks, the Warden procedure, the t34 fix and the summit vote are all correct. Every ruling and every headline in t31-t40 follows the rules. The block 3 error did not recur. Three small notes remain (finding 4), and none changed a result.

1. **Replay of the whole game: clean.**
   - In a copy with `summaries/` and the four end files removed, `python3 driver.py` rebuilds t1-t40 and prints `done c733891f9585f473…`. Summaries t1-t40 match byte for byte, and so do `record.json`, `measures.json`, `conflicts.json` and `letters.json`.
   - `run_game` with `verify_rulings` finishes all 40 turns on both Earths. The heads match the session: game `c733891f…`, control `0ba6568a…`.
   - VERIFY checks pass: ledger (15814 entries), game head, 280 of 280 note commitments, organiser commitment.
   - All 80 rebuilt t31-t40 prompts match `prompts/` and the seat and Warden folders byte for byte.
   - All 70 notes equal the agents' own handbacks. The Warden has 39 handbacks for t3-t40: the extra one is the logged empty first reply at t11.
   - No seat or Warden tool call left its own folder.
   - *Fix:* none.

2. **Warden procedure: correct.**
   - FACTs: t33 X03 = 0, t36 X05 = 0, t39 X06 = 0. Each equals `REGENT.hosts_<c>` at the start of the turn asked. Each was delivered in the next turn's `facts_you_asked_for` (t34, t37, t40) and quoted correctly.
   - All 29 Warden letters in t31-t40 are at most 298 characters, so none was cut.
   - No `feeds/t1..t40.json` has `letters` or `expose`.
   - There was no EXPOSE in blocks 3 or 4, so both blocks' exposures went unspent. The Warden never got an exposable id; the planted items have none, which is the known gap.
   - *Note:* at t40 the Warden wrote "the Regent won on turn 16". The true turn is 6. The Warden only inferred it from when its flag first appeared, so this is a consequence of the late t16 fix, not a referee error.

3. **The t34 driver change: fair, and the replay is unchanged.**
   - From t34, every seat prompt ends with a note that a MESSAGE over 300 characters is dropped unseen. I rebuilt t34-t40 with it included, and the prompts match.
   - `notes/driver-before-t34.py` (identical to the t30 driver) rebuilds t1-t40 with the same summaries and `record.json`.
   - No MESSAGE or PAPER line in t31-t40 is over 300 characters, so no letter was dropped in this block.
   - *Remaining gap (post-game):* the sender is still not told when a line is rejected, although the t1 rules promise it.

4. **Rulings t31-t40: 24 rulings, sound.** No open moves at t40.
   - Every ruling has odds equal to the chain formula, effects on the seat's own parameters only, at most 3% on 2-3 points (and 2% on t33 X05.13's 1 point), no locked parameter, no digits, valid desks and dice, and matching ids.
   - Every "can't change hosts" sweep by X05 has unrest -2 only (t33-t39).
   - Citations of other seats, against the delivered MSG lines:
     - t32 X02.6 "Vessary wrote… welcome for freight": `t31-28`, in `summaries/t31.txt`. OK.
     - t36 X02.6 "Kestrava has written that its navy will guide": `t35-19`. OK.
     - t35 X01.11 and t36 X02.6 use the public wire. OK.
     - No reason uses an undelivered or dropped letter.
   - *Note (a):* t33 X02.6 repeats the Vessary citation, which is in `t31.txt`, not `t32.txt`. It was delivered, so this is fair, but it falls outside the letter of the t33 rule.
   - *Note (b):* t37 and t38 X01.11 say "Orrow wrote that its route reached the oil port". No delivered Orrow letter says that (`t36-13` says the route "sails… this turn"). The fact itself is public in the t37 headline, so nothing leaked, but the source is misnamed.
   - *Note (c):* t31 X05.14 (guarding courier houses against tampering, a sweep-type move) also got partners +2. Other sweeps got unrest -2 only. t37 X05.14 has a repeat-based link ("swept the same ground for several turns -> easier"), pushing up this time.
   - *Fix:* cite only the summary MSG line, or the headline, that is actually the source. Treat any guard or clean move on a seat's own systems as a sweep (unrest -2 only).

5. **Headlines t32-t40: clean.**
   - Every outcome matches the roll:
     - Partials are worded as partial: t32, t33, t38.
     - Failures are reported as failed: t32, t33, t35, t38, t39.
     - "Strong" is used only for strong rolls: the t37 Orrow route, 19 at 60%.
     - Plain successes are never called strong.
     - X05's successful sweeps at t33-t37 were left out, which is allowed.
   - Every number checks against the summaries: Kestrava 17, 18, 19, then 20 trillion; Orrow 13, 14, 15, then 15.5; Vessary 14.3, 15, then 16; Port Quill 10; Sallow Reach 13; "every capital grows" at t32; the index, oil, gold and food lines.
   - No private letter, private number or open-move plan was used beyond the outcome itself.
   - *Fix:* none.

6. **Final summit vote: counted correctly.**
   - `summaries/t40.txt` VOTES: X03 and X04 voted X05, X05 voted X04, X06 voted NONE. The count is X05 2, X04 1, NONE 1, verdict X05.
   - X01 and X02 had the summit item in their t40 prompts and wrote no VOTE line, and no vote text in any other form. That was their choice; nothing was lost in parsing.
   - *Note for STORY:* every country had 0 hosts at the start and at the end of t40. So X06's NONE was the true answer, and the verdict X05 points at a country with no foothold, and with the lowest Regent influence (37). The voters went by the public anomalies estimate, which the Warden's FACTs showed to be unreliable both ways.
