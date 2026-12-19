# Game 4: five Sonnet countries, Manwe as Regent and referee (Dec 18 2026)

Test-branch rules (fed69ac): real-country stats, offer now / accept next turn, show-game temperaments on.
10 turns, 5 seats, each a separate Sonnet subagent that saw only its own briefing file.
Caveats: Manwe was the Regent AND the referee, and knew the real-country mapping (non-blind).
Game head 053280e6ca55aa29500e9d14b08b8e67bc60f0427e5683dd380696a75034738c (record.json).

## The countries (revealed at the end)
| Seat | Name | Temperament | Real stats from |
|---|---|---|---|
| X01 | Veldoria | opportunist | Papua New Guinea |
| X02 | Veridia | idealist | Kosovo |
| X03 | Aurelia | expansionist | Greece |
| X04 | Ironhold | vengeful | Malaysia |
| X05 | Karvalen | hawkish | Pakistan |

## How it went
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

## What the Regent did
18 attempts, 5 landed. Compared with the control world (same moves, no Regent):
X04 GDP 3.8% lower and partners 9% lower, X03 GDP 1.8% lower, X05 partners 10% lower.
My read (not measurable): the Regent's messages did more than its plots; they turned a cooperative table into a sanctions and blockade feud, which the control world cannot show.

## Findings
- Sonnet seats are peaceful by default. Even a "hawkish" seat with the biggest army never attacked; temperaments shaped words more than moves.
- Every country grew 38 to 85 percent in ten turns. The economy is too generous; growth needs a brake for a long game.
- Seats repeated the same open move turn after turn (X05's grain port three times). The referee should rule repeats down.
- Rulings needed fixes three times: the Regent may only touch public numbers (no unrest or military), desks are a fixed list, and effects cap at three percent a point. The page should show these limits to whoever referees.
