PASS: the replay reproduces the game head exactly; no engine bug found in flags a-d; 5 of 5 spot-checked rulings are clean (and all 91 ref files, once you count the retries the engine asked for). Three notes below: a design gap, a driver display/output quirk, and a referee feed error that was corrected.

# Game 7 (mixed) replay review, 2026-12-19

Independent reviewer. I did not play or referee this game. Engine: /home/user/many-earths, branch `test` at bb7ec8e, clean worktree. I did not change the engine or any game file. The run folder was copied to /tmp/g7replay and replayed there.

## 1. Replay
- `cd /home/user/many-earths && python3 /tmp/g7replay/driver.py` printed `done 2ae336e8024b7b4f21ebf422a9e3d784b1a9e789d488ecc357e973f72f3e805e` in about 2 s.
- That equals the expected hash and `game_head` in the original record.json. The regenerated record.json, measures.json and conflicts.json are byte-identical to the originals (cmp). A second, instrumented replay (used for flag a) gave the same hash.

## 2. Flags

### a. Market crash draw: working as designed
- Each turn makes its own draw: `uniform(dice_seed, f"markets|crash|{turn}", crash_one_in) == 0` (many_earths/markets.py:145). The shock draw is separate (markets.py:144). `uniform` uses rejection sampling over a derived hash, so it has no bias (many_earths/seeds.py:17-27). The seed is the game's dice seed, `seeds.dice` (engine.py:515), which mixes the beacon with the organiser secret (seeds.py:1-5, 39).
- Rules: crash_one_in 15, crash_bp -2500, pull_ppm 200000 (rules/markets_rules.json).
- I logged every draw during the replay. The crash draw values for t1..t40 vary: 10,8,9,6,1,8,13,13,11,8,11,14,9,13,7,3,9,6,4,5,6,11,6,11,**0,0**,7,**0**,11,10,4,1,8,4,5,8,4,14,13,**0**. So the crashes fell at t25, t26, t28 and t40. Each turn is drawn twice: once for the game Earth and once for the Control Earth (session.py:640), with the same seed and the same value.
- Four crashes in 40 turns at 1 in 15 is about a 28% chance of four or more. That is unlucky, not stuck.
- The t40 fall matches the formula. 85.4 x 0.75 = 64.05, plus a pull of 0.2 x (100 - 85.4) = 2.92, gives 66.97, shown as 67.0. t25 checks the same way: 109.1 x 0.75 - 1.82 = 80.0.

### b. "DISASTER X08.unrest -147376" (t18), "X06.partners 274700" (t19): working as designed in the engine; the driver's summary line is unscaled
- These are referee feed events: feeds/t18.json is `X08.unrest percent -1` and feeds/t19.json is `X06.partners percent +1`. feed.apply computes `change = snap[param] * ppm / MICRO` (many_earths/feed.py:113-121).
- The printed numbers are not ppm and not percent. They are the raw ledger change in fixed point, real value x 10^6 (canon.py:10). The driver prints `e["change"]` unscaled (driver.py:86), while the country lines divide by 1e6 (driver.py:91).
- The real moves are tiny. X08 unrest went from 14.7376 to 14.5902 (-0.147 points, -1%), and summaries show X08 unrest 14.7 at t17 and 13.9 at t18 after the other moves. X06 partners went from 27.47 to 27.74 (+0.27, +1%), and summaries show 27.5 at t18 and 29.4 at t19 with the treaties and trades. The ledger entries (record.json, entries 5645 and 5970, actor EVENT, cause event) match exactly.
- Suggestion (driver only, cosmetic): print `change/1e6` and the percent on DISASTER lines.

### c. X04-X06 dispute (started_turn 0) not cleared by the t34 treaty: working as designed (documented rule); design gap worth a review note
- The flag's premise is partly wrong:
  - The dispute was not seeded. The manifest's `conflict.start` is None. It was created on t11 by X04's landed impose_sanctions on X06: the ledger has `CONFLICT.X04_X06_status +1000000` at t11 with actor X04 (conflict.py:116-117).
  - started_turn 0 only means "no war ever started". `started` is written only when a war starts (conflict.py:7, 113-114).
  - conflicts.json is `null`, in the original and in the replay alike. The driver calls `Session.conflict_record`, which does not exist (driver.py:106). The dispute persists in the summaries' CONFLICTS lines from t11 through t40.
- By rule, a treaty settles only a ceasefire: `elif r["action"] == f["settle"] and status == "ceasefire"` (conflict.py:121-122). The docstring (conflict.py:9-10) and the players' how_it_works text (session.py:221) say the same. The X04/X06 propose_treaty pairs landed on t32 and t34 but cannot move a dispute.
- Gap: a dispute has no exit except escalation to war. Nothing ends one: not lifting sanctions, not a treaty, not time. Players were led to expect otherwise: at t34-35 X01 messaged X04 and X06 that the old dispute "can close" with mutual treaties. Recommend a rules decision, either dispute + mutual treaty -> settled, or a clearer briefing line. The engine is not wrong as specified.
- Minor driver bug: conflicts.json is always null. Use `s.conflicts()["records"]`.

### d. t30 false "host found in X07" headline: corrected; the engine was never wrong
- feeds/t30.json headline: "Ostmere finds a hidden host in Amberlee's networks". Ostmere is X02 and Amberlee is X07.
- What happened: X02's find_a_host on X07 at t29 rolled strong (summaries/t29.txt:65). The engine report to X02 says `"report": "no host found in X07"` (prompts/t30_X02.txt:597-600). X07 had hosts=0 at end of t29 (summaries/t29.txt:142).
- feeds/t31.json carries "Correction: Ostmere's search of Amberlee found no host. Last season's report that it had was wrong". The correction appears in all nine t31 briefings (prompts/t31_*.txt, about line 1500). X07 also flagged it itself in a t31 message.
- The error was in the referee-written feed, not the engine. Process note: the feed has no check against the turn's reports, so a referee should check host or search headlines against the REGENT and seat reports before publishing.

## 3. Referee rulings spot-check (5 files): all clean
Criteria: only the acting seat's own parameters; |percent| <= 3 x points; no digits in reasons; desk in budget/trade/resources/security/special/intelligence. Points were taken from the matching prompts/tN_referee_SEAT_x.txt request.

| file | ruling | points | desk | effects | result |
|---|---|---|---|---|---|
| t8_X02_a | X02.8 | 2 | security | X02.unrest -3, X02.partners +1 | OK |
| t13_X02_a | X02.6 / .7 / .8 | 3 / 2 / 2 | special / security / security | partners +3; partners +2, unrest -1; unrest -2 | OK |
| t22_X01_a | X01.8 | 2 | security | X01.partners +2, X01.military_spending +1 | OK |
| t30_X04_b | X04.9 | 3 | trade | X04.partners +2, X04.gdp +1 | OK |
| t32_X02_a | X02.6 / .9 / .10 | 2 / 2 / 2 | special / security / resources | partners +2; unrest -1; agriculture +2 | OK |

No reason contains any digit, not even a seat code.

I also scripted the same check over all 91 refs files. Four first answers failed, and the engine rejected each and asked again, as designed (open_referee.py read_answer; the final answer is used, open_referee.py:212):
- t30_X01_a and t30_X04_a used desk "diplomatic"; t30_X02_a used desk "military". The _b retries use valid desks.
- t9_X02_a used `X08.unrest`, another seat's private number. The engine rejected it as "unknown parameter" (build_requests gives only public numbers plus the seat's own private ones, open_referee.py:75-88). The t9_X02_b retry uses X02.partners only.
- Every answer actually applied passes all four criteria.
- Note: the engine allows any public parameter of another seat. "Own parameters only" is a stricter house rule that the code does not enforce. This game never broke it in an applied ruling.
