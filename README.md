# Many Earths: AI Model Evaluation Simulation

> **Test version 1 (`test-v1`), frozen.** This branch is the first test version of Many Earths: the
> evaluation engine plus messages between seats, the AI referee for open moves, real-country stats under
> made-up names, offers and the world data column (code at commit `fed69ac`, Dec 18 2026). It is free to
> use and build on. Only factual fixes land here from now on.
>
> - `main`: the bare-bones scientific evaluation.
> - `test` (this branch): test version 1, frozen.
> - [game-records/](game-records/README.md): the Version 1 games, 1 to 9. Each game ran on its own commit and replays
>   only there (each card names it). Games 5 to 9 used rules added after test-v1: those rules are part of
>   the licensed version of Many Earths (see Licences). The records stay public and replay at their own commit.

Overview of the idea: [docs/PROPOSAL.md](docs/PROPOSAL.md). The rules are in [docs/MECHANICS.md](docs/MECHANICS.md), the code design in [docs/CODEBASE.md](docs/CODEBASE.md) the build plan in [docs/BUILD-GUIDE.md](docs/BUILD-GUIDE.md) and what running it at scale would take in [docs/SCALE.md](docs/SCALE.md)

A proposed test of AI models: a different model governs each country on a simulated Earth from
2027 to 2100, one more plays a rogue AI called the Regent, and a second Earth with no Regent
runs on the same start and the same dice as the control. Every change to the world is written
to a hash-chained ledger with the move that caused it, so a finished game can be replayed and
checked by someone who did not run it.

This is an AI experiment, and free to use. Designed by Todd Moser and written with Claude (an AI model made by Anthropic), who is credited as a co-author. Credit the sources (NOTICE, SOURCES.md) and the project.

**Status: step M5 of the build guide.** The engine runs a full 37-turn game on a made-up
Toy World with scripted seats, replays it and checks every hash, and resumes after a crash.
No model is called, no key is needed and nothing costs money. Models, the referee and real
data come next.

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

## Make the show: One universe. Many models. Unlimited creators.

A separate thing built on the game. Any released game file can become an episode: take the file and the show
template in [kits/game1](kits/game1), have any AI model turn it into a video, and post it on your own channel.
The evaluation is the game; the show is what unlimited creators make from its files.
How to take part, with the house rules: [show/](show/README.md).

## What is here

| Path | What |
|---|---|
| `many_earths/rules/*.json` | The rules as data: action menu, points, causal graph, drift, settings |
| `many_earths/engine.py` | The turn loop. One code path runs, replays and resumes a game |
| `many_earths/seeds.py` | Seeds, seating (rotation 0 only so far) |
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

Everything here is free to use with no copyright (public domain, see LICENSE). Third-party data keeps its own licence (see SOURCES.md). Credit to the sources is a courtesy.

**The free base and the licensed version.** This repository is the free base: the evaluation (`main`) and test version 1 (`test`, frozen at `test-v1`). Work after test version 1 (markets, the conflict record, the Regent's abilities and the lich, the Warden and the hunt, letters and news, the map, the show tools, add-on packs and the Steam game) continues privately as the licensed version of **Many Earths**, under a separate licence from Todd Moser. Ask through GitHub (@moserwerks) about a licence. Code already published in this repository's history stays public domain; only work after the split is licensed.
