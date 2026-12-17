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

How a variation is added: one named setting in the manifest, one clearly marked place where the player guide
or the briefing changes, a test that the base game is unchanged when the setting is off, and a line in the
results table saying which variation produced the run. Prewritten and carried goals are files whose hash is
recorded too, so the goals each seat held can be checked afterwards.
