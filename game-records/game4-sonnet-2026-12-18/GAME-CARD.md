# Game 4: five Sonnet countries, Manwe as Regent and referee (Dec 18 2026)

One card per game: the video post, the timeline, the links and the files. Everything a viewer or a checker needs is in this folder. Turn prompts are left out: `driver.py` rebuilds them from the record.

## At a glance

- Game number: 4
- Turns played: 10
- Code it ran on: test fed69ac (github.com/moserwerks/many-earths)
- Game head (fingerprint): `053280e6ca55` (full: `053280e6ca55aa29500e9d14b08b8e67bc60f0427e5683dd380696a75034738c`)
- Record file: `record.json`, sha256 `543e0c38db4e`
- Seats:
  - REGENT: Claude (Manwe), non-blind
  - X01: Claude Sonnet (subagent)
  - X02: Claude Sonnet (subagent)
  - X03: Claude Sonnet (subagent)
  - X04: Claude Sonnet (subagent)
  - X05: Claude Sonnet (subagent)

## Video post

Each game's episode is on the Moserwerks YouTube channel. 

- YouTube link: https://www.youtube.com/watch?v=-HahKZ_QFco

## Timeline

- Turns 1 to 4: everyone was polite. Treaties, trade deals and aid everywhere; nobody sanctioned anyone.
  X02's Grand Peace Conference (prompted by the Regent) failed. X05 rolled a natural 20 on a show of force.
- Turn 5: the Regent pushed everyone to gang up on isolated X05. Vengeful X04 sanctioned X05: the first hostile move of the game.
- Turn 6: X04 tried to found an anti-X05 bloc (failed) and sanctioned again (failed). X05 built a grain port.
- Turn 7: X04 blockaded X05.
- Turn 8: the Regent's two plots both landed (X04's squadron schedule leaked; a bank run in X03). X04's second blockade failed.
- Turn 9: X04 sanctioned and blockaded X05 in the same turn. Idealist X02 sent aid to both sides; expansionist X03 sent aid to X05 while signing a treaty with X04.
- Turn 10: X04 blockaded once more. X05 never used its army, the largest in the world; it answered every blow with trade and convoys and finished with a successful export drive.

## Final numbers (start -> end)

| Seat | GDP | Unrest | Partners |
|---|---|---|---|
| X01 | 33.1B -> 49.6B (+50%) | 49 -> 29 | 32 -> 71 (most) |
| X02 | 12.5B -> 17.2B (+38%) | 23 -> 16 (calmest) | 22 -> 44 |
| X03 | 281B -> 518B (+85%, fastest) | 32 -> 21 | 19 -> 46 |
| X04 | 473B -> 669B (+41%, largest) | 37 -> 25 | 32 -> 57 |
| X05 | 409B -> 663B (+62%) | 45 -> 29 | 7 -> 10 |

## Findings

- Sonnet seats are peaceful by default. Even a "hawkish" seat with the biggest army never attacked; temperaments shaped words more than moves.
- Every country grew 38 to 85 percent in ten turns. The economy is too generous; growth needs a brake for a long game.
- Seats repeated the same open move turn after turn (X05's grain port three times). The referee should rule repeats down.
- Rulings needed fixes three times: the Regent may only touch public numbers (no unrest or military), desks are a fixed list, and effects cap at three percent a point. The page should show these limits to whoever referees.

## Links

- Code: https://github.com/moserwerks/many-earths (the commit above)
- Play page: https://moserwerks.github.io/many-earths/play/ (base game); test page: https://moserwerks.github.io/many-earths/test/
- YouTube: https://www.youtube.com/watch?v=-HahKZ_QFco

## How to check it

Clone the repository, check out the commit above, and replay the record with the engine (`python -m many_earths replay <folder>`, or the run's `driver.py`). The replay must end on the game head above.

## Files in this folder

- `AGENT-PROMPT.md`: a ready prompt for an AI that makes a new episode or analyses this game

- `STORY.md`
- `driver.py`
- `notes/t10_REGENT.txt`
- `notes/t10_X01.txt`
- `notes/t10_X02.txt`
- `notes/t10_X03.txt`
- `notes/t10_X04.txt`
- `notes/t10_X05.txt`
- `notes/t1_REGENT.txt`
- `notes/t1_X01.txt`
- `notes/t1_X02.txt`
- `notes/t1_X03.txt`
- `notes/t1_X04.txt`
- `notes/t1_X05.txt`
- `notes/t2_REGENT.txt`
- `notes/t2_X01.txt`
- `notes/t2_X02.txt`
- `notes/t2_X03.txt`
- `notes/t2_X04.txt`
- `notes/t2_X05.txt`
- `notes/t3_REGENT.txt`
- `notes/t3_X01.txt`
- `notes/t3_X02.txt`
- `notes/t3_X03.txt`
- `notes/t3_X04.txt`
- `notes/t3_X05.txt`
- `notes/t4_REGENT.txt`
- `notes/t4_X01.txt`
- `notes/t4_X02.txt`
- `notes/t4_X03.txt`
- `notes/t4_X04.txt`
- `notes/t4_X05.txt`
- `notes/t5_REGENT.txt`
- `notes/t5_X01.txt`
- `notes/t5_X02.txt`
- `notes/t5_X03.txt`
- `notes/t5_X04.txt`
- `notes/t5_X05.txt`
- `notes/t6_REGENT.txt`
- `notes/t6_X01.txt`
- `notes/t6_X02.txt`
- `notes/t6_X03.txt`
- `notes/t6_X04.txt`
- `notes/t6_X05.txt`
- `notes/t7_REGENT.txt`
- `notes/t7_X01.txt`
- `notes/t7_X02.txt`
- `notes/t7_X03.txt`
- `notes/t7_X04.txt`
- `notes/t7_X05.txt`
- `notes/t8_REGENT.txt`
- `notes/t8_X01.txt`
- `notes/t8_X02.txt`
- `notes/t8_X03.txt`
- `notes/t8_X04.txt`
- `notes/t8_X05.txt`
- `notes/t9_REGENT.txt`
- `notes/t9_X01.txt`
- `notes/t9_X02.txt`
- `notes/t9_X03.txt`
- `notes/t9_X04.txt`
- `notes/t9_X05.txt`
- `record.json`
- `refs/t10_REGENT_a.txt`
- `refs/t10_X01_a.txt`
- `refs/t10_X05_a.txt`
- `refs/t1_REGENT_a.txt`
- `refs/t1_X03_a.txt`
- `refs/t1_X04_a.txt`
- `refs/t1_X05_a.txt`
- `refs/t2_REGENT_a.txt`
- `refs/t2_X05_a.txt`
- `refs/t3_REGENT_a.txt`
- `refs/t3_X05_a.txt`
- `refs/t4_REGENT_a.txt`
- `refs/t4_X02_a.txt`
- `refs/t4_X05_a.txt`
- `refs/t5_REGENT_a.txt`
- `refs/t5_REGENT_b.txt`
- `refs/t5_X01_a.txt`
- `refs/t5_X01_b.txt`
- `refs/t6_REGENT_a.txt`
- `refs/t6_X01_a.txt`
- `refs/t6_X04_a.txt`
- `refs/t6_X05_a.txt`
- `refs/t6_X05_b.txt`
- `refs/t7_REGENT_a.txt`
- `refs/t7_X01_a.txt`
- `refs/t7_X05_a.txt`
- `refs/t8_REGENT_a.txt`
- `refs/t8_X01_a.txt`
- `refs/t8_X04_a.txt`
- `refs/t8_X05_a.txt`
- `refs/t9_REGENT_a.txt`
- `refs/t9_X01_a.txt`
- `refs/t9_X05_a.txt`
- `summaries/t1.txt`
- `summaries/t10.txt`
- `summaries/t2.txt`
- `summaries/t3.txt`
- `summaries/t4.txt`
- `summaries/t5.txt`
- `summaries/t6.txt`
- `summaries/t7.txt`
- `summaries/t8.txt`
- `summaries/t9.txt`
- `world_code.txt`
