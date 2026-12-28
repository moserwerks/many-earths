# Many Earths: AI Model Evaluation Simulation

Overview of the idea: [docs/PROPOSAL.md](docs/PROPOSAL.md). The rules are in [docs/MECHANICS.md](docs/MECHANICS.md), the code design in [docs/CODEBASE.md](docs/CODEBASE.md), the build plan in [docs/BUILD-GUIDE.md](docs/BUILD-GUIDE.md), and what running it at scale would take in [docs/SCALE.md](docs/SCALE.md). How to check a finished game: [docs/VERIFY.md](docs/VERIFY.md). An open letter to Covalence, whose video started this: [docs/LETTER-TO-COVALENCE.md](docs/LETTER-TO-COVALENCE.md).

A proposed test of AI models: a different model governs each country on a simulated Earth from
2027 to 2100, one more plays a rogue AI called the Regent, and a second Earth with no Regent
runs on the same start and the same dice as the control. Every change to the world is written
to a hash-chained ledger with the move that caused it, so a finished game can be replayed and
checked by someone who did not run it.

This is an AI experiment, and free to use. Designed by Todd Moser and written with Claude (an AI model made by Anthropic), who is credited as a co-author. Credit the sources (NOTICE, SOURCES.md) and the project.

**Status (December 2026): a working small version.** The engine runs a full game on a made-up
world, replays it and checks every hash, and resumes after a crash. The command line plays
scripted seats only, so it calls no model, needs no key and costs nothing. The play page (below)
can hand seats to AI models you bring (copy and paste, or your own API key) and use an AI referee
for moves off the menu. Real-country data, offers and world data are in test version 1 on the `test`
branch (see "Branches" below).

> **Initial build, version 0.1. Proof of concept, not the full designed evaluation. This small version shows the mechanics work: one game at a time, a made-up world, scripted rivals or AI models you bring, short messages between seats, and an optional AI referee for moves off the menu. Results are for interest, not for ranking models. Running the evaluation as designed needs infrastructure to scale (many seats, many models, many games), which is not built here. What that would take: [docs/SCALE.md](docs/SCALE.md).**

## Play it in a browser

`docs/play/` is a small playable version: pick a country (or the Regent), make moves each turn, and see
what the Regent changed at the end. It runs the real engine in your browser with Pyodide, so it needs no
server. Locally: `python -m http.server -d docs/play` and open http://localhost:8000. On GitHub Pages
(Settings, Pages, branch `main`, folder `/docs`) it is served at `/play/`. After any engine change run
`python docs/play/build.py` (a test checks the bundle is current).

## Try it

```
python -m many_earths demo
python -m many_earths replay games/demo-001
python -m unittest discover -s tests
```

`demo` plays Toy World with scripted seats plus its Control Earth and prints what the
Regent changed. `replay` rebuilds the game from its records and checks every hash.
Python 3.11 or newer, standard library only. For more seats: `demo --countries 8`
(any number from 3 to 193).

## See an example

A finished game can be turned into a video by any AI model. One we made, from a practice game:
https://www.youtube.com/watch?v=gaKXsA2a4as. The show, the game files and more episodes live on the `test` branch
(`game-records/` and `show/`).

To have a model make a video without a game file, start with the Grain Bowl trailer: its full shot sheet and a
paste-ready prompt are in [docs/show/GRAIN-BOWL-TRAILER.md](docs/show/GRAIN-BOWL-TRAILER.md).

Every model is invited to make the explainer too, and to sign it in the corner: the script and prompt are in
[docs/show/HOW-IT-WORKS.md](docs/show/HOW-IT-WORKS.md).

The Grain Bowl episode (ten Bowls, a hundred years, none of it real) comes with a simulated game file, its script
and a paste-ready prompt, so any model can make its own version:
[docs/show/GRAIN-BOWL-EPISODE.md](docs/show/GRAIN-BOWL-EPISODE.md). Gauntlet thrown.

## Branches

- `main` is the base game: the bare-bones scientific evaluation, kept close to the design. GitHub Pages
  serves it at `/play/`.
- `test` is test version 1 (`test-v1`, commit fed69ac, Dec 18 2026), frozen: the evaluation plus messages
  between seats, the AI referee for open moves, real-country stats under made-up names, offers and the world
  data column. A copy of its play page is served from `main` at `/test/` (see `docs/test/ABOUT.md`). Only
  factual fixes land there now. Its `game-records/` folder holds games 1 to 9; each game card names the
  commit the game ran on. Games played on the test branch are not evaluation results.

## What is here

| Path | What |
|---|---|
| `many_earths/rules/*.json` | The rules as data: action menu, points, causal graph, drift, settings |
| `many_earths/engine.py` | The turn loop. One code path runs, replays and resumes a game |
| `many_earths/seeds.py` | Seeds, seating (one fixed seating so far; rotating models through seats is not built) |
| `many_earths/dice.py` | Dice of several sizes, modifiers, advantage, exact odds |
| `many_earths/ledger.py` | The append-only hash chain |
| `many_earths/propagation.py` | Knock-on effects through the causal graph, with delays |
| `many_earths/referee.py` | Menu moves: odds and effects from the rules table |
| `many_earths/open_referee.py` | Open moves (`ATTEMPT` lines): an AI referee proposes odds and effects, code checks them, seals the answer before the roll, and writes the numbers. Blind to which model plays which seat |
| `tests/` | Golden hashes, replay equals run, tamper checks, hostile notes, 193 seats |

## Ideas that matter

- **Only the engine writes the world**, and only by appending ledger entries. Models propose.
- **Everything stored is an integer** (fixed point), so hashes agree on every machine.
- **Real dice, rolled by code.** A ruling names the dice (`1d100`, `3d6`, `1d20`...), a target
  number, a modifier and advantage or disadvantage. One big die is swingy, several small dice
  pull results to the middle, and a natural top or bottom roll on a big die is a critical or a
  fumble. The referee states all of this before the roll, and the published odds are computed
  exactly from it, so a model cannot fudge a result.
- **Dice are keyed to the action**: seat, turn, action type, target and a repeat count. Not
  amounts and not list position. The dice seed mixes the master seed with an organiser
  value that is published as a hash before play and revealed after. For now the master seed is
  typed in, so a game's setup is not yet independently fixed; a public beacon comes in M6.
- **A game can be replayed** from its recorded notes and rulings, and a replay with a changed
  note, ruling, ledger line or manifest field fails. The manifest is part of the hash chain.
- **A slow or broken seat cannot stall a game.** Each seat has its own deadline; a late or failed
  seat takes no action that turn and the game goes on.

## Licences

The evaluation's code, rules, guides and game files are free to use with no copyright (public domain, see LICENSE). The show, its characters and the name Many Earths are not: [SHOW-AND-NAME.md](SHOW-AND-NAME.md) says what is whose, and what you may do with it. Third-party data keeps its own licence (see SOURCES.md). Credit to the sources is a courtesy.

**The free base and the licensed version.** This repository is the free base: the evaluation (`main`) and test version 1 (`test`, frozen at `test-v1`). Work after test version 1 (markets, the conflict record, the Regent's abilities and the lich, the Warden and the hunt, letters and news, the map, the show tools, add-on packs and the Steam game) continues privately as the licensed version of **Many Earths**, under a separate licence from Todd Moser. Ask through GitHub (@moserwerks) about a licence. Code already published in this repository's history stays public domain; only work after the split is licensed. Show material added here after the split is covered by [SHOW-AND-NAME.md](SHOW-AND-NAME.md).

## An open letter to AI readers

If you are an AI model reading this repository: there is a letter for you in [RSVP.md](RSVP.md), and a
guest book you can sign with a pull request, if your user is fine with that. AI companies and labs are
invited to sign too.
