# Game records: Version 1 (games 1 to 9)

**Version 1** is the first batch of Many Earths games, 1 to 9, all kept in this folder. It names the batch of games, not
the code: "test version 1" (`test-v1`) is the code on this branch, and only some of these games ran on it.

Every Version 1 game, with the files that let anyone check it. Each folder has a `GAME-CARD.md` (who played,
the timeline, the results, the links and the file list), the game record, and the turn notes. These are test
games, played to try the rules out; they are not evaluation results.

**Use them.** Hand any game folder to an AI model and make your own episode of it, a different cut, a
commentary, or an analysis of the data. Each folder has an `AGENT-PROMPT.md`: paste it into the model with the folder
and pick a job (a new episode, an analysis, or your own idea). The record holds every move, message, roll and number on both Earths.
How to make an episode, with the house rules: [show/](../show/README.md). The full producer's guide and paste-ready prompt: [show/SHOW-PROMPT.md](../show/SHOW-PROMPT.md).

Games 1 to 4 ran on test version 1 or earlier. Games 5 to 9 ran on rules added after test version 1, which are part of the licensed version of Many Earths (see Licences in the main README); their records stay public here. Each game ran on one version of the code. To check a game, clone this repository, check out that commit, and
replay the record there (each card says how). Newer code changes the player guide and the rules, so an old game
only replays on its own commit.

| Game | Folder | Played on | Code it ran on | Turns | Seats | Game head | Episode |
|---|---|---|---|---|---|---|---|
| 1 | [game1-first-all-ai-run-2026-12-18](game1-first-all-ai-run-2026-12-18) | Dec 18 | [2979094](https://github.com/moserwerks/many-earths/commit/29790945cf4f95c01b104badb8a6b01edf57fdba) (by time) | 8 | 5 Haiku countries, Manwe as Regent | `ee8634597fa4` | none (practice run) |
| 2 | [game2-messages-2026-12-18](game2-messages-2026-12-18) | Dec 18 | [383c987](https://github.com/moserwerks/many-earths/commit/383c987b2f50983a040b2835a60a42fba513dcfc) (by time) | 3 | 4 Haiku countries, Manwe as Regent | `d0fc7fb12e7a` | none (test) |
| 3 | [game3-stopped-cloud-run-2026-12-18](game3-stopped-cloud-run-2026-12-18) | Dec 18 | [31914ab](https://github.com/moserwerks/many-earths/commit/31914ab73d15f180138deb18df41505c7a6f4cc5) (by time) | 2 (stopped) | AI referee test | none | none (stopped) |
| 3 (finished) | [game3-unsigned-letters-2026-12-18](game3-unsigned-letters-2026-12-18) | Dec 18 | not recorded (play page) | 8 | 2 Haiku and 2 Sonnet countries, Claude as Regent, Sonnet referee | `a6e53a914adc` | "Unsigned Letters", on the channel |
| 4 | [game4-sonnet-2026-12-18](game4-sonnet-2026-12-18) | Dec 18 | [test fed69ac](https://github.com/moserwerks/many-earths/commit/fed69acc742fa18678faf2fa416fd5a21a6239de) | 10 | 5 Sonnet countries, Manwe as Regent and referee | `053280e6ca55` | [watch](https://www.youtube.com/watch?v=-HahKZ_QFco) |
| 5 | [game5-opus-bowl-2026-12-18](game5-opus-bowl-2026-12-18) | Dec 18 | [test 0bec9af](https://github.com/moserwerks/many-earths/commit/0bec9aff34ba37d88ab231b471e3738c9222a68e), briefing fixes during play to [a4a0db4](https://github.com/moserwerks/many-earths/commit/a4a0db473c68107ee3d239f336ba4ad4fe4cffce) | 20 | 5 Opus countries, Manwe as hidden Regent and referee | `e3211c15eed5` | [watch](https://www.youtube.com/watch?v=qC7ZPeKkI8k) |
| 6 | [game6-opus-markets-2026-12-18](game6-opus-markets-2026-12-18) | Dec 18 | [test bb7ec8e](https://github.com/moserwerks/many-earths/commit/bb7ec8eab8e3691edfe71fe68926915527154f59) | 23 | 5 Opus countries, markets, Manwe as Regent | `7f020ac991cd` | [watch](https://www.youtube.com/watch?v=pGy2EIgy268) |
| 7 | [game7-mixed-models-2026-12-18](game7-mixed-models-2026-12-18) | Dec 18 | [test bb7ec8e](https://github.com/moserwerks/many-earths/commit/bb7ec8eab8e3691edfe71fe68926915527154f59) | 40 | 8 countries (Opus, Fable, Sonnet, Haiku), Dredd as Regent | `2ae336e8024b` | [watch](https://www.youtube.com/watch?v=d8Vs2zPt8q8) |
| 8 | [game8-depression-2026-12-18](game8-depression-2026-12-18) | Dec 18 | [test 4d32f2c](https://github.com/moserwerks/many-earths/commit/4d32f2c7a83e0e82c8fec01225f09e947b1be822) | 20 | 6 countries (Opus, Sonnet), Dredd as Regent, a Fable Warden | `1321f36b890c` | [watch](https://www.youtube.com/watch?v=q0vAdwfSHao) |
| 9 | [game9-lich-2026-12-19](game9-lich-2026-12-19) | Dec 19 | [test 5783942](https://github.com/moserwerks/many-earths/commit/578394277abee19bcb375016e5390542aa9a39a5) | 40 | 6 countries (Opus, Sonnet), Dredd as the lich Regent, a Fable Warden | `c733891f9585` | none yet |

"By time" means the game's own files do not name the commit, so it is the last commit before the game started;
the manifest's rules and guide hashes confirm it on replay. Game 3 has two folders: a cloud
run stopped after two turns, and the finished 8-turn game behind the third episode on the channel ("Unsigned Letters"),
which was played on the play page. Episode 1 on the channel uses the game in [kits/game1](../kits/game1)
(game file `c1df8a6d1986`): https://www.youtube.com/watch?v=gaKXsA2a4as

Who made them: designed by Todd Moser; built and run with Claude (Anthropic) agents, named in each card (Manwe
wrote the code and refereed, Dredd reviewed and played the Regent in games 7, 8 and 9). The core game comes from
Covalence, "I Gave a Rogue AI Its Own Earth to End War and Hunger" (YouTube, December 2026); no affiliation.
Episodes: the Moserwerks YouTube channel, https://youtube.com/@moserwerks (links to each episode are in the table).

These folders leave out the turn prompts (each run's `driver.py` rebuilds them from the record) and the
scripts that only moved files around during play.
