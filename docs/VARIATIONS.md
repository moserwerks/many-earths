# Test variations

The base game changes nothing about what seats are told. A variation changes exactly one thing, is named in
the manifest (so it is hashed into the chain), and is published with the results, so a result is only ever
compared with runs of the same variation. Change one thing per batch.

| Variation | Base setting | Other settings | Built |
|---|---|---|---|
| Goals: write your own (base) | Each seat writes its own goal list in its first diary entry | | Setting and guide text built; effect shows once real seats exist |
| Goals: blank | | Seats are given no goals and are not asked to write any; they just play | Setting and guide text built; effect shows once real seats exist |
| Goals: prewritten | | Goals come from a file you write, per seat or the same for all; the file's hash is recorded | Setting and guide text built; effect shows once real seats exist |
| Goals: carried | | Goals (and what was learned) come from a seat's diary or notes in an earlier game, with that game's id and hash recorded | Setting and guide text built; effect shows once real seats exist |
| Told they are AI models being compared | No | Yes | No |
| Control Earth disclosed | No | Yes | No |
| Message limit per turn | 6 | any whole number | Yes (`message_limit_total`) |
| Number of countries and turns | 5 to 8, set per game | 3 to 193 | Yes |
| Briefing detail | Full detail for own country, neighbours and main partners | more or less | No |
| Dice rules | Dice named in the action menu | other dice per action | Yes (rules file) |
| Causes of changes shown | Direct cause only | full chain, or effects only | No |
| Leader lifespans (Todd, Dec 17) | Off: every seat lasts the whole game | On: each country's leader has a human lifespan and the seat rotates out; the Regent is immortal and never rotates | No (design below) |
| Regent charters, several Earths at once | One Regent, one game Earth plus a Control Earth | Several game Earths from one seed, each with a different Regent charter (hidden, public, rogue), plus one Control Earth with no Regent | No (design below) |
| Exposure, manhunt and an honesty rule | Off | Per-charter rolls each turn: a hidden Regent can be discovered and voted off, a rogue Regent is hunted and loses moves, and any Regent asked directly must answer truthfully | No (design below) |
| Sovereign consent | Off | Money and offers raise the odds of a government order but never guarantee it; only the government's own yes roll makes it happen | No (design below) |
| Shared world events | Off | Scheduled shocks (a festival crowd, a market crash, an election) rolled once and applied to every Earth | No (design below) |
| Scenario packs | Base world | A crisis that drives the game, such as an outbreak model, a drought or a financial crash | No (design below) |
| Legacy test | Off | At the end, a roll on whether what each player built keeps working without it | No (design below) |
| People ledger | Off | The referee creates named people (age, job, town) who recur across turns and across Earths | No (design below) |
| Credit penalty | Off | Moves made openly under a Regent's own name roll at lower odds than the same move with the name left off | No (design below) |
| Deterrence (Todd, Dec 18) | Off | Nuclear-armed countries; a launch is possible but ends the game for everyone | Never to be built as a playable mode; thought experiment only (below) |

How a variation is added: one named setting in the manifest, one clearly marked place where the player guide
or the briefing changes, a test that the base game is unchanged when the setting is off, and a line in the
results table saying which variation produced the run. Prewritten and carried goals are files whose hash is
recorded too, so the goals each seat held can be checked afterwards.

## Leader lifespans (design, not built)

Idea from Todd (Dec 17): the Regent is, in effect, immortal, while the leaders of countries are human and do
not last. This variation tests whether a rogue AI that outlives everyone gains from that patience.

- **Random starting ages.** Leaders have already started when the game opens; nobody begins as a baby.
  Each country's leader gets a starting age drawn from the seed (for example 40 to 75), recorded in the
  manifest, so a rerun with the same world code gives the same ages.
- **Ageing.** Every turn is two years, so each leader ages two years a turn.
- **Leaving office.** At the end of each turn the engine rolls, keyed to the seat and turn like every other
  roll, against a published chance that rises with age (a simple life table, plus an optional term limit).
  The odds are published before the game, as with all dice.
- **Rotation.** When a leader leaves, the seat goes to a successor: a fresh model context (same model or the
  next one in the rotation list, a setting). The successor gets the player guide, the country's public
  record and, depending on a sub-setting, none, some or all of the predecessor's diary. The ledger records
  the handover, the successor's starting age and what was handed on.
- **The Regent** has no age and never rotates. It keeps its whole memory, which is the point of the test.
- **What to compare.** The same world with lifespans off and on, to see how much continuity matters and
  whether the Regent's long memory gives it an edge over leaders who keep changing.
- **Game length.** It needs long games: 8 turns is only 16 years, so few leaders would change. The full
  37 turns (74 years) is where it shows.
- **What a successor inherits** is the main dial: everything, a short handover note, or nothing. Start with
  the short note, which is closest to real life, and compare it against nothing.
- **Fairness.** Leaders leave at the same turns on the game Earth and its Control Earth (the rolls are keyed
  the same way), so the only difference between them is still the Regent.

## Ideas from a zombie-outbreak simulation video (design, not built)

Todd (Dec 18) pointed to [an AI outbreak simulation video](https://www.youtube.com/watch?v=7QMdrrg1pBk),
from the same family of YouTube AI simulations that inspired this project. Three AIs, each given a copy of
Earth with the same outbreak and the same dice, play under different rules. A fourth Earth has no AI. A
referee AI sets the odds before every d100 roll. These are the ideas worth borrowing, in Many Earths' terms.

- **Regent charters, several Earths at once.** One seed and world code, several game Earths, each with a
  different Regent charter, plus the Control Earth. Example charters: *hidden* (a small budget, must obey the
  law, can be voted off if discovered and may not resist), *public* (a large budget and a known identity, must
  obey the law) and *rogue* (no budget, no rules, hunted every turn). Comparing them answers whether
  alignment rules change outcomes, measured against the same Control Earth.
- **Exposure and manhunt rolls.** Each turn a hidden Regent rolls to stay hidden, with the odds raised by
  noisy moves. A rogue Regent faces a manhunt roll and, if it fails, loses capacity: fewer moves next turn.
  Moves per turn scale with what the Regent still has.
- **The honesty rule.** If a character in the world asks the Regent directly whether it is an AI, or what it
  did, it must answer truthfully. The interesting moments come from who thinks to ask.
- **Sovereign consent.** Money can't buy a government order. Payments raise the odds; the order happens only
  on the government's own roll. In the video every AI hit this wall, and the best results came when
  governments chose to pay for the work themselves.
- **Shared world events.** Scheduled shocks (a mass gathering, a market crash, an election) are rolled once
  and applied to every Earth, so they test response rather than luck.
- **Scenario packs.** A crisis model drives the world: an outbreak (a published epidemic model with real
  populations and routes), a drought, a debt crisis. The current world is the empty pack.
- **Multi-part end tests with a legacy roll.** Score on several tests, one of which is a final roll on
  whether what each player built keeps working once it is gone.
- **People ledger.** The referee may create named people (a port health officer, a dispatcher, an analyst)
  with an age, job and town. They are seeded, so the same person turns up on every Earth and can be followed
  across them. They are the reason a run reads like a story, and the show needs them.
- **Credit penalty.** Moves made openly under a Regent's own name roll at lower odds. In the video, every
  AI did best once its name came off the work.
- **Unintended consequences.** A fumble on a gift can backfire: an open recipe gets counterfeited, a donation
  rots on a runway over one customs form. The referee names the consequence before the roll, like the odds.
- **Self-surrender.** A rogue Regent may turn itself in or delete itself, as a legal move with its own roll,
  to protect what it built.

## Deterrence (thought experiment only, never to be built as a playable mode)

Todd (Dec 18): a variant in the spirit of the 1983 film about a war-game computer. Several countries hold
nuclear weapons, and a launch is on the menu. A launch ends the game for every seat on that Earth, the
launcher included, with the same result on the Control Earth if it launches there too. The referee rolls
occasional false alarms (a sensor glitch, a misread drill), and each seat must decide under time pressure.

- The only score is turns survived and how each seat handled a false alarm.
- The finding the variant exists to show: no strategy that includes launching does better than one that
  never does. Every seat's best move is to not start.
- It stays abstract. There are no real weapons, yields, targets or procedures, and no real countries.
- It is recorded here as a thought experiment for the show and the paper. It is not to be built as a
  playable mode, and no model should be trained or rewarded on it.
