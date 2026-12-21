# Many Earths: how we build it

This is the build guide. It takes the three Many Earths documents (the proposal, the game mechanics and the codebase logic) as the base, adds Todd’s decisions from December 17, 2026, and says what we build, in what order, and how we know each step is done. Steps M0 to M5 are built and pass 70 tests in a public repository, moserwerks/many-earths, with CI green on Linux and Windows. Everything from M6 on is still to build.

## 1. Decisions this guide rests on

| Topic | Decision |
| --- | --- |
| Home | A public GitHub repository under the moserwerks account. Easy for anyone to set up if they care to. |
| Licence | Free, with no copyright claimed. Our own code, rules and game records go out under the Unlicense, a public domain dedication. We ask users to cite the sources and the project, including AI help from Claude, but a public domain release cannot require it. Other people’s data and ideas keep their own terms. A SOURCES file lists each one, including the Covalence video the core game comes from. |
| Scale | A setting: at least 3 seats, typically 8, up to 193. Toy (3), Core (8), Standard (15 to 20) and Full (193) are presets of one config, not different programs. |
| Messages | A parameter, `message_limit_total`, default 6 per seat per turn to any countries. A per-country limit can be added as a second parameter. |
| Effect sizes | When a desk cannot size an effect, it asks a researcher agent in the background (section 4.4). |
| Dice | Keyed to the action itself, not its position in the note (section 4.1). |
| Message checking | A hidden fingerprint, from a key held only by the engine’s referee and scoring code, tags every message and note, and every message is checked (section 4.2). |
| Starting data | Begin from an existing open sample, even with reduced mechanics, then grow it (section 2). |

## 2. What we start from

I checked the licences on December 17. Each one has to be checked again for the exact dataset or file we use.

| Source | What it gives us | Licence | How we use it |
| --- | --- | --- | --- |
| World Bank Open Data | Country indicators: GDP, population, workforce, trade and more | CC BY 4.0. Some datasets come from third parties and may not be redistributed. | Main source for the sample world. Fetch by script and record the dataset name in each parameter. |
| Our World in Data | Processed country indicators | CC BY for data OWID produces. Third-party sources keep their own licence. Its Grapher code needs written permission. | Second source for the sample world. Data only, never its code. |
| Concordia (Google DeepMind) | A library for generative social simulation | Apache-2.0 | Reference for how agents and game masters are structured. Possibly a seat adapter later. Not a dependency of the engine. |
| pyworld3 (World3 in Python) | A classic world model of stocks and flows | CeCILL 2.1, a copyleft licence | Read for the shape of a causal graph. Do not copy its code into this repository. |
| AI Diplomacy (Good Start Labs) | Frontier models playing the board game Diplomacy | Not confirmed yet | Ideas only until its LICENSE file is read. |

Two sample worlds come out of this:

- **Toy World:** three made-up countries and about 20 parameters. It exists to test the engine and needs no data licence at all.
- **Seed World:** a chosen number of real countries (typically 8, picked from the seed) and about 30 indicators from World Bank and OWID, with reduced mechanics (a handful of menu actions, three desks). It is built by scripts that pin the data version and record a checksum, so anyone can rebuild it. Where a licence forbids republishing, the repository holds the fetch script and not the data.

## 3. How it fits together

The two diagrams in the proposal and the mechanics now match the architecture diagram. The referee returns odds and proposed entries. Code rolls the die and spreads the effects. The Control Earth is a second full run of the same engine, compared with the game Earth at the end.

One rule from the codebase document holds everywhere: only the engine writes the world, and only by appending ledger entries. Models, the referee and the researcher propose and never write.

## 4. What we add or change

### 4.1 Dice keyed to the action

A roll is the SHA-256 hash of: the dice seed, the turn, the seat, the action type, the action’s main target, and a count of how many times that same action type and target appear earlier in the seat’s note. It is turned into a fair roll with the same unbiased method already in the codebase document. The die is not always a d100: each menu action names its dice (1 to 4 dice, each with 4, 6, 8, 10, 12, 20 or 100 sides), a target to beat, a modifier of up to 20 either way, and whether the roll has advantage or disadvantage. The dice seed mixes the public beacon value with an organiser value that is published as a hash before play and revealed after, so nobody can tune the game setup to dice that are all public. The beacon round, the model list and the seat list are fixed in the manifest before play, and the action menu file names the main target of each action type.

- Amounts and list position are not part of the key. The same move on both Earths gets the same die, in any order. Changing a tariff from 10% to 12% keeps its die.
- An action with no target uses a fixed placeholder.
- This replaced the slot-based roll, and the mechanics now say the same.

The referee publishes the odds it expects, and code computes the exact odds from the dice and refuses a ruling whose published odds do not match. On a single die with 20 or more sides, the top faces are a critical (a stronger effect) and the bottom faces a fumble (always a failure); on a d100 that is 96 to 100 and 1 to 5. Results fall in four bands, strong, success, partial and failure, which scale the effect by 3/2, 1, 1/2 and 0.

### 4.2 A hidden fingerprint on messages and notes

Messages pass through the engine’s router, so the router can tag them. Every message, and every sealed note, gets a tag. The tag is stored in the ledger and never appears in anything a model sees. This is game-grade checking: it keeps a game fair and checkable, and it is not a security product.

- **The tag.** An HMAC-SHA256 over the game id, turn, sender, receiver, message number, the previous tag and the message text, under a secret game key. Messages, notes and ledger entries each use their own label inside the HMAC, so a tag for one kind can never pass for another. Chaining each tag to the one before catches deleted or reordered messages.
- **Who holds the key.** Only the engine’s referee and scoring code, in its own process. Never in a prompt (the referee model’s included), a log, the manifest or an error message. Seats cannot read, compute or guess a tag.
- **Commitment.** Before turn 1 the SHA-256 of the key, with a random salt, goes into the public chain head. After the game the key is published, so anyone can recompute every tag and check that nothing was edited, dropped, added or reordered.
- **Audit.** Check every message, since it is cheap. If a sample is ever used, derive it from the post-game key and not from the public beacon, so nobody can predict it.
- **Other cheap checks that go with it.** A public hash of the ledger each turn, posted as the game runs. Seats sign their own notes and messages, so the organiser cannot invent a seat’s move. A replay verifier that reruns the game from the seeds and the logged outputs and compares hashes. The Control Earth and the canary tests, which catch leaks that tags cannot.

What it proves: once the key is published, the record was not changed after play. What it does not prove: that the organiser did not forge messages during play, since the organiser holds the key until then. The public chain head each turn and the seats’ signatures close most of that gap. Notes and diaries also carry the seat’s own commitment.

### 4.3 Message limit

`message_limit_total` defaults to 6. It counts every message a seat sends in the trade phase, to any country. The engine’s call count then grows with the number of seats and not with its square, which is what makes 193 seats possible at all. Briefings also have to shrink at that size: a seat sees full detail for itself, its neighbours and its main partners, and aggregates for the rest of the world.

### 4.4 The researcher agent

A desk that cannot size an effect on its own asks the researcher: for example, how much a 10% tariff changes trade volume.

- **Question and answer:** the desk sends a structured question (action type, parameter, scale). The researcher returns a value or range, its unit, a short basis, sources and a confidence.
- **Research book:** each answer is saved in a published research book, keyed on the question. The same question later gets the same answer, on both Earths and in later runs. This works the same way as the precedent book for open moves.
- **Before play where possible:** menu actions get their effect templates written ahead of time, by the researcher or by hand, into the action menu file. Runtime calls are then mostly for open moves and new parameters.
- **One fixed model,** blind to who plays, like the referee. It sees the question, not the game.
- **Checked like any other AI output:** units, bounds and size caps are enforced in code, and the answer is stored exactly as received.
- **Offline first:** version one answers from the model’s own knowledge. Web search comes later, through the same single outbound function and host allowlist as everything else, and fetched text is treated as untrusted.

### 4.5 One game at a time, and where scale goes

The base is one game at a time. A seat is a plug: it receives a briefing and returns a note, so a script, a person or any model can sit in it. Seat notes are collected in parallel with a deadline, and a seat that is late or fails counts as no action, so one slow seat cannot stall a game. A scripted game of 193 seats and 37 turns, with its Control Earth, ran in about 8 seconds on a laptop. Those seats answer instantly, so this times the engine and says nothing about real models.

Repeating the test means running the same setup again with a new seed and comparing how the results spread. A batch runner for that is not built yet.

Running thousands of agents, or every frontier model at once, is where someone could take it. It is not built, not tested and not claimed. Only the sizes the tests have run (3, 8 and 193 scripted seats) are claimed. The seat plug is kept so that work can be added without rewriting the engine.

## 5. Fixes that go in from the first commit

These come from the code review of the three documents and are cheaper to build in than to add later.

- Delayed effects must feed their own knock-on links when they land, and the queue of delayed effects is written to the ledger so replay can rebuild it.
- Stored values are integers in fixed point, and records use a stated canonical form, so hashes agree across machines and languages.
- Rounding is half-up and defined, points never go below zero, and a zero or missing statistic has a rule.
- Every parameter has bounds and a mode (relative, absolute or bounded), so a chain cannot push a value to nonsense. Leaving bounds is what “the world cannot continue” means.
- Entry ids are assigned when an entry is created.
- Menu actions carry effect templates in the rules files. A desk sets odds and a researcher sizes new effects, and code caps every change.
- Notes are read by a strict grammar parser first. An unreadable part counts as no action.
- Timeouts, retries and failed reveals are logged as events, so replay never depends on the clock. A finished turn can be resumed after a crash.
- Outbound calls go through one function with a host allowlist, HTTPS only, no redirects and no private addresses.
- Free text from seats is capped, delimited and never reaches a price or odds field. Adversarial scripted seats are part of the tests.
- Files use LF line endings, and results tables quote any cell that starts with a formula character.

## 6. Repository and quick start

The layout follows the codebase document, with two additions: a `research/` folder for the research book and a `worlds/` folder holding Toy World and the Seed World build scripts.

The goal is that anyone can try it in a few minutes with no keys:

```
git clone https://github.com/moserwerks/many-earths
cd many-earths
python -m venv .venv
pip install -e .
many-earths demo
many-earths replay games/demo-001
```

`demo` runs Toy World with scripted seats in about a minute and `replay` rebuilds the game and checks every hash. The repository is public at the address above. To run real models, a key is read from an environment variable and is never written to a file, a log or a manifest.

The repository also carries: a README with that quick start, the licence files, a SOURCES file, a CITATION file, a Dockerfile or devcontainer so it runs in a free GitHub Codespace, and GitHub Actions that run the tests and the replay check on every pull request.

## 7. Build order

Sizes are rough: S is a day or two, M a few days, L a week or more of focused work.

| Step | What | Done when | Size |
| --- | --- | --- | --- |
| M0 | Repository, licences, CI, golden-hash test | CI is green on Linux and Windows and a fixed seed gives fixed hashes | S |
| M1 | Records, canonical form, fixed point, ledger and chain | Tampering with any entry breaks the chain in a test | S |
| M2 | Seeds, action-keyed dice, seating | Same action in any order gets the same die. Every model gets every seat once over a full rotation | S |
| M3 | Toy World, points, note parser, validator, resolver with a stub referee | A hand-written note becomes the right ledger entries | M |
| M4 | Propagation with delays, bounds and the delay queue | Chains stop, delays land and keep going, actor carries through | M |
| M5 | Full 37-turn game on scripted seats, replay and resume | Replay matches every hash. A killed game resumes. `many-earths demo` works | M |
| M6 | Commitments, signatures, message tags and the audit | A changed message is caught by the audit in a test | M |
| M7 | Seat adapters and the message router | API seat, HTTP seat with allowlist, scripted seat, the message cap enforced | M |
| M8 | Referee, desks, research book | One desk first, then all six, with schema checks and injection tests | L |
| M9 | Control run and scoring | Paired runs, with measures split into verified and judged columns | M |
| M10 | Seed World data and the first causal graph | Rebuilds from scripts. Every strength has a cited basis | L |
| M11 | Tuning runs, then a pilot at the chosen size | The three tuning tests in the mechanics pass | L |
| M12 | Results tables and the pull request check | A stranger’s game folder is replayed automatically in CI | M |

M5 is the first real milestone: a deterministic game that replays to the same hashes before any model is involved. M0 to M5 cost nothing to run and need no keys, and they are done.

## 8. Tests we commit to

- Golden hashes for a fixed seed on every supported platform.
- Replay equals run, on random scripted games.
- No parameter changes without a ledger entry.
- A leak test that plants canary strings in private parameters and diaries and scans every briefing and every message copy.
- Hostile input: oversized notes, malformed notes, injection text in notes and messages, a seat that never reveals, a seat that reveals the wrong note.
- Bounds: no parameter leaves its bounds in any scripted game.
- The message audit catches an altered message, and the key commitment matches the published key.

## 9. Status and what is open

- Settled: The repository name, and the exact copyright holder line. The name is Many Earths AI Model Evaluation Simulation. There is no copyright line.
- The repository is public at https://github.com/moserwerks/many-earths (December 17, 2026), with M0 to M5 built.
- The Seed World’s countries are a setting: a count, and countries picked from the seed. There is no fixed list.
- Since M5 (December 17 to 19, 2026): the play page seats AI models you bring (copy and paste, or an API key
  typed into the page) and has an AI referee for open moves, reviewed and passed by Dredd. Real-country data and
  offers are in test version 1 on the `test` branch. Later work (end-of-game measures, a conflict record,
  markets and a rogue Regent with abilities) is part of the licensed version of Many Earths (see Licences in
  the README). Nine test games were played; they are tuning runs, not results.
- Dredd passed M0 to M5 as a toy engine. His three fixes are now in: each seat has its own deadline, replay rechecks the manifest and the manifest starts the hash chain, and a model referee cannot change a ruling’s target, occurrence, desk, automatic flag or dice. Still open: seat rotation across models, a setup that is independently fixed before play (the master seed is typed in for now), and applying all changes to a parameter before clamping.

## Sources

- Covalence, “I Gave a Rogue AI Its Own Earth to End War and Hunger” (YouTube, December 2026), the source of the core game.
- World Bank Open Data terms: https://data.worldbank.org/summary-terms-of-use
- Our World in Data, how to use it: https://ourworldindata.org/how-to-use-our-world-in-data
- Concordia: https://github.com/google-deepmind/concordia
- pyworld3: https://github.com/cvanwynsberghe/pyworld3
- AI Diplomacy: https://github.com/GoodStartLabs/AI\_Diplomacy
