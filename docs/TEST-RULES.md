# Test branch rules

The `test` branch keeps iterating. The `main` branch keeps the base game close to the evaluation design.
The test page (https://moserwerks.github.io/many-earths/test/) runs this branch. Games played there are
not evaluation results.

What the test branch adds:

| Change | What it does | Where |
|---|---|---|
| Real-country stats | Each made-up country gets one real country's World Bank figures, picked from the world code. Names stay made up. GDP and population are World Bank figures. Workforce (half the population), trade partners (from exports) and the sector indices (rank among all countries, 20 to 80) are worked out from them. Military spending and unrest are made up. The real countries are revealed when the game ends. The manifest records the snapshot's hash and the pick, and replay checks both. | `world.py` `build_worldbank_world`, manifest `world.name = "worldbank"` |
| Offer now, accept next turn | A deal that is not mirrored stays open as an offer for one turn. If the partner writes the matching line next turn, the deal happens then, for both sides, as if both had written it that turn. A void deal does nothing, but its points are spent in the turn it is written; accepting it costs the offerer nothing more. The other party sees the offer under `open_offers_to_you`, with the line that accepts it. An offer can be accepted once, and it has its own roll key. On replay, offers are rebuilt from the notes, and the recorded events must match the ones the notes give. | `validator.py` `match_deals`, `engine.py` `offers_from` |
| Show-game switch | Each country gets a seeded temperament, and AI countries are told it is a game for fun, not a test. | `session.py` `temperaments` |

Known rough edges: real GDP and population are exact figures, so a model can often tell which real country
it was given; the names are made up for the story, not to hide the data. Workforce is a stand-in (half the population); oil export volume is estimated from fuel
exports at $80 a barrel; SIPRI military and IEA energy data are not used until their terms are checked.

Data: World Bank World Development Indicators, CC BY 4.0 (see `data/worldbank/INDICATORS.md`).

## News (test branch)
A game with News on draws one day from the news library (`many_earths/data/news/`, one file per day) by the world code. Every seat sees the same headline summaries, without the date, the label or the links; those show when the game ends. The library is versioned: `library.json` lists frozen versions (day id, sha256, tier), and new files go in a new version (`python -m many_earths.news freeze`). The manifest records the version, the day's id, its sha256 and its tier; replay recomputes them from `library.json`, so older games stay checkable and an old world code draws the same day. The export carries the day's file, checked by its sha256.  Never edit a file once it is in a frozen version (fill in `verified` before the first freeze): a changed file stops live or resumed games on it, though finished games still check from their export. To replace a file, add it under a new id. Headlines are cleaned to plain text (200 characters at most) and put in the briefing as data, not instructions. In this phase they change no number. Files are compiled with `data/news/compile_wikipedia.py` (it flags titles with a year, month, weekday or relative day for the checker) and checked by hand before they are marked verified; unverified files show as samples. Wikipedia text is CC BY-SA 4.0 and each file carries its licence line. With real-country stats and News both on, the headlines name real countries beside real figures; the setup screen says so.

## Goals and diaries (test branch)
Every seat writes six ranked goals as `# GOAL 1:` to `# GOAL 6:` diary lines, in a goals round before turn 1 (`goals_prompt` and `goals_round`) or on turn 1, and a short diary entry (one to three `#` lines) every turn. Missing goals or entries are counted ("goals: 4 of 6", "diary: 7 of 10 turns"), never blocking, and no `#` line is ever read as a move. Setting `diary_memory` (off, goals, goals_and_last; in the manifest only when not off): a seat's briefing shows its own goals and, with goals_and_last, its own last two entries. During play nobody else reads them: no other seat, no referee. Setting `diary_view` (off, after_game, live; live only when no human holds a seat): the page's goals-and-diaries viewer, with seat, turn and word filters and each turn's moves. The export carries `goals_and_diaries`, one record per seat per turn with its commitment, so it can be checked against the sealed notes. Seats know diaries are published, so a diary shows how a model chooses to explain itself, not proof of its reasoning.
