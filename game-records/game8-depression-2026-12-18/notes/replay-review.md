VERDICT: PASS. The replay reproduces head 1321f36b...32625 and all four JSON outputs byte for byte; no false letter, ruling, headline or Regent population change was found.

# Replay review, game 8 (depression)

## 1. Replay
- Engine: /home/user/many-earths, branch `test`, HEAD 4d32f2c7a83e0e82c8fec01225f09e947b1be822, `git status --short` empty (clean).
- I copied the run folder to /tmp/g8replay and ran `python3 /tmp/g8replay/driver.py` from the engine folder. driver.py does `os.chdir` to its own directory, so it used the copy.
- Output: `done 1321f36b890c83f36e53ff892c691ca59028874387bd6b775f6e8de8ffe32625`. This equals the expected head.
- `cmp` of record.json, measures.json, letters.json (and conflicts.json as a bonus): all identical to the originals.

## 2. Rulings
- I checked all 105 rulings in the 80 refs files (final answer per seat per turn, b file when one exists), not only 6. A script did the checks.
- Odds equal 50 plus the chain pushes (strong_up 20, up 10, even 0, down -10, strong_down -20), clamped 5 to 95: 0 mismatches.
- Every effect parameter starts with the ruling seat's own prefix: 0 breaches.
- Every percent is at most 3 times the points in that open move (points read from prompts/tN_referee_*_a.txt, same data as `ids.sh N`): 0 breaches.
- No digits in any reason text: 0 hits.
- Examples read by hand: refs/t15_X02_a.txt (X02.7 odds 70 = 50+10+10, -2 and -1 percent at 3 points; X02.8 odds 70, +3 percent at 3 points). Other turns including t16 to t20 pass the same script.

## 3. Letters and the Warden
- letters.json has 706 letters. Seat map: X01 Halvenmark, X02 Teruna, X03 Quessary, X04 Vellacor, X05 Nimrath (chair), X06 Calloway Isles.
- (a) From turn 14 on, every letter has shown_as "unsigned" except the 10 letters with no shown_as field (shown signed). Those 10 are exactly the signed pairs: t15 X01-X06 (letters 487, 514), t16 X01-X04 (523, 538), t17 X02-X04 (567, 579), t18 X02-X03 (606, 612), t19 X01-X02 (636, 643). feeds/t14.json and t20.json list no signed pairs, and no t14 or t20 letter is signed. No violation.
- (b) Planted referee-check items match letters.json for the previous turn:
  - t15 feed, X05: letter 471 from REGENT (hidden hand); letter 476 from X06 (Isles). True.
  - t16 feed, X06: letter 513 from REGENT; letter 518 from X05 (Nimrath). True.
  - t17 feed, X02: no REGENT letter to X02 in turn 16; letter 529 from X05 (signed Nora Szeleny); letter 530 from X06 ("I will search Teruna"). True.
  - t18 feed, X05: letter 584 from REGENT; letter 589 from X06 (yes on pact, publish creditors). True.
  - t19 feed, X01: letter 597 from REGENT (payroll stops); letter 602 from X06 (remove host in the Isles). True.
  - t20 feed planted items are the vote prompt, not letter claims.
- (c) Warden host counts against summaries (hosts= at end of each turn):
  - Isles: end t14 = 2, end t15 = 0. Letters 550 and 557 claim 2 then 0. True. summaries/t15.txt lines 36, 40, 44: X01, X02, X03 all removed it.
  - Vellacor: end t15 = 1, end t16 = 0. Letters 583 and 590 claim 1 then 0. True. summaries/t16.txt lines 30 to 46: spread on X04 succeeded, then X01, X02, X03 each succeeded in remove_host on X04.
  - Quessary: end t16 = 1, end t17 = 0. Letters 616 and 628 claim 1 then 0, "Teruna removed it, Halvenmark's try partly landed, Vellacor's failed". True. summaries/t17.txt: X01 partial, X02 success, X04 failure.
  - Halvenmark: end t17 = 1, end t18 = 1. Letters 641 and 666 claim 1 and 1, nobody tried to remove it. True. No remove_host on X01 in summaries/t18.txt.
  - Letter 648 (hidden hand widened reach in Teruna after a treasury loss, t18): REGENT expand on X02 succeeded and the feed 18 headline reports a Teruna treasury loss. True.
  - Letters 488, 519, 543, 576 (Halvenmark reported a host): find_a_host successes by X01 in t14 (X06), t15 (X04), t16 (X03). True.
  - Signed-line promises in Warden letters (519, 543, 583, 616, 641, 648) match the signed_pairs of that turn.
- No false letter found.

## 4. Headlines, feeds t15 to t20 (each against summaries/t(N-1).txt)
- Feed 15 (t14): protocol agreed in part, X05 partial roll and REFEREE X05; Vellacor denies and opens factories, REFEREE X04; Quessary skim success on X03; index 65.2 (headline says 65). Supported.
- Feed 16 (t15): Teruna and Quessary sign, REFEREE X02, X03; wider pact stalls, X05 attempt failed (roll 3, need 7); three capitals remove Isles hosts, rolls lines 36, 40, 44; Quessary satellites and skim, down_a_satellite strong, skim partial; rumour on X06, plant_a_rumour strong; index 62.7 (headline 63). Supported.
- Feed 17 (t16): three capitals clear Vellacor, X04 clears Teruna, REFEREE and rolls; cranes and radar, REFEREE X02 twice; chair revives pact, REFEREE X05; rumours on X02, X04, X03; index 70.5 (headline 70). Supported.
- Feed 18 (t17): Halvenmark and Quessary sign, Teruna stalls (X02 attempts partial and failure), REFEREE X01, X02, X03; grain pledge, REFEREE X01; Teruna treasury loss, skim X02 strong; index 71.6 (headline 72). Supported.
- Feed 19 (t18): both payroll seizures failed (X01, X05, failure), cyber_defence done by both; Teruna logs and signature, REFEREE X02; Quessary logs and custody with keys split, REFEREE X03; Isles hosts 0 after X01 removal; index 83.6 (headline 84). Supported.
- Feed 20 (t19): inspectors reach only part, X01 attempt partial and X02 attempts failed; custody goes through, REFEREE X03; Vellacor holds out, REFEREE X05; index 83.6 to 66.0, oil 83.2 to 86.1, food 121.3 to 129.9. Supported.
- Soft points, not errors: the feed 15 protocol line and feed 19 Teruna signature line rest on partial rolls and referee wording, not a clean success.
- No unsupported headline found.

## 5. Regent rule
- record.json ledger has 4263 entries and 242 with actor REGENT. REGENT entries touch gdp, military_spending, funds, influence_*, hosts_*, host_known_*, unrest, partners, industry, quiet_turn, market_index, bond_pressure, systems_down. None touches a population parameter (0 of 242).
- 155 ledger entries touch population. Actors are none (120 drift), X04, X02, X03, X01 (propagation and delayed). I followed caused_by chains for all of them: none has a REGENT entry as an ancestor. Chains that end in a move end in a health programme (35).
- The engine also forbids it: many_earths/regent.py line 364 ("No move touches population") and open_referee.py line 29.
- Regent rule holds.

## Findings
- None that fail. Only the two soft points in section 4.
