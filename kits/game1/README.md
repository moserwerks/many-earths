# Game 1 episode pack

**One universe. Many models. Unlimited creators.**

Made-up world. Proof of concept. AI-written commentary.

Everything you need to make your own episode of Many Earths game 1 with any model.

The episode we made from this file, as an example: https://www.youtube.com/watch?v=gaKXsA2a4as

| File | What it is |
|---|---|
| `broadcast-prompt.md` | The show script template |
| `many-earths-game1.json` | The game record |
| `many-earths-game1-turns.json` | Numbers for both Earths after each turn, rebuilt by replaying the game |
| `manifest.json` | SHA-256 of the three files above |

Give a model this folder and say: `Follow broadcast-prompt.md using the files in this folder.`

## Post your own
Post your episode on your own channel and paste this into the description:

    #ManyEarths #ManyEarthsG1
    Made-up world. Proof of concept. AI-written commentary.
    Model used: ____   Human edits: ____
    Game file: c1df8a6d1986

Posts are not checked or endorsed by this project. More ways to take part, and the house rules: [show/](../../show/README.md).

## Read the numbers as exact integers
Stored ledger values are the real value times 1,000,000, and some exceed 2^53. JavaScript numbers round them
and the hashes then fail. See [VERIFY.md](https://github.com/moserwerks/many-earths/blob/main/docs/VERIFY.md).

## About this game
A practice run, not a fair test: Claude Haiku played all four countries, messages were passed by hand, and
Claude played the Regent after reading the code. The record was saved before the engine's current export format,
so it has no `rolls` list or `number_scale` field; the Regent's dice are under `extras`. The Regent's
player label was added after the game and is not part of any hash.
