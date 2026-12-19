# Fantasy pack: combat table (first build)

Many Earths is a set of worlds. This pack is a fantasy one: a small party of characters, a referee, and fights
fought on a square grid with the rules of the System Reference Document 3.5 (the SRD), used under the Open Game
License 1.0a. It is an add-on: nothing in the base game imports it, and it does not change any game file.

**This first build is combat only.** Skills (picking locks and so on), magic outside a fight, and adventuring
come next, in that order.

## The idea: a thin table and a referee who rules

The table does not know the rules of the game. It knows only what can be counted:

- a **board**: the map's squares, what blocks movement, what costs double, what gives cover;
- **tokens** on it, each with hit points, nonlethal damage, speed and conditions;
- **initiative**, rounds and turns, and each turn's **action budget** (one standard, one move, one 5-foot
  step; the SRD 3.5 text has no swift or immediate actions, so neither does the table). A character who has
  not had a turn yet is flat-footed and cannot make attacks of opportunity;
- **keyed dice**: every roll is fixed by the game's seed, the turn, and a hash of the whole ruling, so the same
  game always rolls the same, and changing a ruling in any way rolls new dice;
- **condition clocks**: "for 3 rounds" ends at the right turn by itself;
- **hit point states**: disabled (0), dying (-1 to -9), dead (-10), staggered and unconscious from nonlethal
  damage are set by the table from the numbers. The referee marks a dying character "stable" when the roll
  says so;
- a **record**: plain sentences, each entry carrying the hash of the one before, so the fight can be replayed
  from its inputs and checked.

Everything else is the **referee's ruling**. For each action the referee writes down, before any dice roll,
which actions it uses, which SRD rules apply (file and heading), why, which dice to roll against what number,
and what happens on a hit or a miss. The table checks the counting (enough actions left, a legal path, a known
target), rolls, applies the effects and writes the record. A ruling that breaks the counting is refused and
changes nothing. A non-player then reads the record and grades each ruling: right, defensible, or wrong.

That keeps the rules in the SRD, where they are written, and makes the referee's judgement the thing being
tested.

**Who holds the seed.** The setup entry commits to the seed (a hash of it) and to the map and character
sheets, so a published record proves which fight it was. Whoever knows the seed can work out every roll in
advance. In a real fight the seed is chosen by someone who is not the referee and kept by the table until the
fight ends, then revealed so anyone can replay it. In the rehearsal the referee plays every side, so the seed
is in the open. A ruling the table refuses tells the referee nothing about the dice: every branch is checked
before anything is rolled, and any change to the ruling rolls different dice.

Other counting rules: any square that blocks movement counts as a wall corner for diagonals, and `delay`
follows the SRD's "Initiative Consequences of Delaying" (the delayer acts after the named token from then on).
`start`, `delay`, `end_turn` and rulings are all or nothing: a refused call changes nothing and is refused the
same way on replay.

## Files

| Path | What it is |
| --- | --- |
| `combat/board.py` | The grid: squares named like `D5`, movement cost (diagonals 5-10-5, rough ground double, no cutting wall corners), drawing the board as text. |
| `combat/dice.py` | Dice like `2d6+1` or `1d20-2`, rolled from the game's seed. |
| `combat/table.py` | The table: tokens, initiative, turns, action budget, rulings, conditions, record, replay, export. |
| `scenes/drowned-bell/` | The first scene: a dockside tavern bar fight, 4 on 5. `map.json`, `tokens.json` (character sheets), `drowned-bell.svg` (the background picture), `rehearsal.py` and `demo-record.json`. |
| `tools/draw_background.py` | Draws a scene's background picture from its `map.json`, so the picture always matches the grid. |
| `watch.html` | A page that plays a fight's record back on the board: tokens move, hit point bars change, the record and the rules cited are shown. |
| `LICENSE-OGL.txt` | The Open Game License 1.0a with this pack's Section 15 copyright notice. |

The SRD text itself is **not** in this repository. The referee works from a plain-text copy kept with the
project's files (converted from an online SRD 3.5 mirror, 108 pages, with the license page). A ruling cites it
as `text/<page>.txt: <heading>`, for example `text/actionsInCombat.txt: Critical Hits`.

## How a seat moves its own token

A seat writes one line, and the referee turns it into a ruling:

```
MOVE Tamsin C6
```

or with the squares it walks through, so it can choose its route around tables and spilled ale:

```
MOVE Tamsin C7 C6 D5
```

`parse_move` reads the line. The table refuses a path that is too long, walks through a wall or an enemy,
cuts a wall corner, or ends on someone.

## A ruling

```json
{"actor": "Tamsin", "uses": ["move", "standard"], "path": ["C6"],
 "cite": ["text/actionsInCombat.txt: Unarmed Attacks", "text/rogue.txt: Sneak Attack"],
 "why": "Bolt has not acted, so he is flat-footed and open to sneak attack ...",
 "say": "Tamsin ducks under a table edge and drives a small fist into the back of Bolt's knee.",
 "rolls": [{"for": "sucker punch at Bolt", "dice": "1d20+7", "vs": 10,
            "natural_1_and_20": true, "threat": 20,
            "hit": [{"target": "Dockhand Bolt", "nonlethal": "-1d2-2d6"}],
            "confirm": {"dice": "1d20+7", "vs": 10,
                        "hit": [{"target": "Dockhand Bolt", "nonlethal": "-1d2"}]}}]}
```

| Field | Meaning |
| --- | --- |
| `actor` | Who acts. |
| `uses` | Which parts of the budget it spends: `standard`, `move`, `full` (both), `five_foot`, `free`, `none`; off the actor's own turn only `aoo` (attack of opportunity, limit per round, never while flat-footed), `free`, `none`. |
| `cite` | Required. The SRD rules it rests on, as `text/<page>.txt: <heading>`. |
| `why` | Required. The referee's reasoning in plain words, with the numbers. |
| `path` | Squares walked, in order. Needs a move, a full-round action or a 5-foot step. `max_squares` overrides the speed (a charge, a withdraw); `through` lists enemy squares the referee allows walking through (a tumble that worked). |
| `rolls` | Each roll: `for`, `dice`, and optionally `vs` (meet or beat), `effects` (always), `hit` / `miss`. `natural_1_and_20` applies "a natural 1 always fails, a natural 20 always succeeds" (attacks and saves). `threat` is the lowest natural roll that threatens a critical; `confirm` is the confirmation roll and its extra effects, rolled only on a threat. |
| `effects` | Applied without a roll: `hp` (negative is damage, positive is healing, capped at full), `nonlethal` (written the same way), `add` a condition (not one of the hit point states, which the table sets; with `rounds`, it ends by itself at the start of that turn N rounds later), `remove`, `move_to` (pushed, pulled, teleported; a wall is refused before rolling, a square someone stands in just leaves the target where it is, so nothing is ever refused after the dice), `off_board` (fled, out of the fight), `note`. |
| `say` | The narration, first in the record entry. |

Damage dice can be strings (`"-1d8-3"`), rolled by the table, or plain numbers.

## The first fight: the Drowned Bell

Four pre-built 3rd-level characters (a halfling rogue, a cleric, a wizard and a ranger) against five locals in
a dockside tavern: two dockhands, a card cheat with a hidden blade, the cook (who boxes), and a bard who will not
stop playing. The map has a bar counter you can vault (rough ground and cover), tables and stools, spilled ale,
a barrel, a stair, a cold hearth, a locked strongbox behind the bar, and the rope that holds up the iron
chandelier over the middle of the room.

`rehearsal.py` plays round 1 (and the start of round 2) with the referee running every side, to show the table
working; it writes `demo-record.json`, which `watch.html` plays by default. In the real fight four seats play the
party and the locals are played by the villain player.

To watch it, serve the pack folder and open the page:

```
python3 -m http.server 8000 --directory packs/fantasy
```

```
http://localhost:8000/watch.html
```

## Not in this build yet

- The map does not change during a fight (a stool picked up, a door broken, the chandelier dropped): the
  referee says so in words and notes it on a token.
- Size and reach are the referee's to rule (every token is one square).
- Attacks of opportunity are not detected by the table: the referee calls them, and the table counts them.
- Seat prompts, the shared table talk, side letters, experience, items and the character sheet's back page
  (the game record of items, diseases and hit points) come with the next steps.

## License

The game rules this pack uses, and the rules text in its character sheets and rulings (abilities, classes,
feats, spells, combat statistics and the references to SRD sections), are **Open Game Content** from the System
Reference Document 3.5, used under the Open Game License 1.0a (`LICENSE-OGL.txt`). The pack's code, the scene,
its story, map, picture and character names are original to Many Earths and are not Open Game Content; outside
the Open Game Content, the rest of this repository's license applies.

The pack uses no Product Identity. It calls the person who runs the game "the referee", and makes no claim of
compatibility with any trademark.
