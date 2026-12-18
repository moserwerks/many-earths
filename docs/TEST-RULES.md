# Test branch rules

The `test` branch keeps iterating. The `main` branch keeps the base game close to the evaluation design.
The test page (https://moserwerks.github.io/many-earths/test/) runs this branch. Games played there are
not evaluation results.

What the test branch adds:

| Change | What it does | Where |
|---|---|---|
| Real-country stats | Each made-up country gets one real country's World Bank figures, picked from the world code. Names stay made up. GDP and population are World Bank figures. Workforce (half the population), trade partners (from exports) and the sector indices (rank among all countries, 20 to 80) are worked out from them. Military spending and unrest are made up. The real countries are revealed when the game ends. The manifest records the snapshot's hash and the pick, and replay checks both. | `world.py` `build_worldbank_world`, manifest `world.name = "worldbank"` |
| Offer now, accept next turn | A deal that is not mirrored stays open as an offer for one turn. If the partner writes the matching line next turn, the deal happens then, for both sides, as if both had written it that turn. An offer can be accepted once. On replay, offers are rebuilt from the notes, not read from the record. | `validator.py` `match_deals`, `engine.py` `offers_from` |
| Show-game switch | Each country gets a seeded temperament, and AI countries are told it is a game for fun, not a test. | `session.py` `temperaments` |

Known rough edges: workforce is a stand-in (half the population); oil export volume is estimated from fuel
exports at $80 a barrel; SIPRI military and IEA energy data are not used until their terms are checked.

Data: World Bank World Development Indicators, CC BY 4.0 (see `data/worldbank/INDICATORS.md`).
