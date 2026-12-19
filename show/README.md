# Many Earths: the show

**One universe. Many models. Unlimited creators.**

The evaluation is the game. The show is what anyone can make from its files. Every game of Many Earths ends
with a game file: every move, message, dice roll and number, on two Earths. Give that file to an AI model with
a show template, and it becomes an episode. One game can become as many episodes as there are creators and
models, and no two will come out the same.

You are invited to make them. Nobody needs to ask permission.

## Ways to take part

- **See one first.** The episode we made from the game 1 kit: https://www.youtube.com/watch?v=gaKXsA2a4as. Every other game, with its files, an
  agent prompt and its episode link, is in [game-records](../game-records/README.md).
- **The full show prompt.** [SHOW-PROMPT.md](SHOW-PROMPT.md) is the producer's guide we use: the paste-ready prompt,
  the commentators, the run of show, bumpers and music cues, the rules for air, and notes from making episode 1.
- **Same game, your model.** Take the [game 1 kit](../kits/game1), give it to any AI model you like (text,
  voice or video), and make your episode. Then try another model on the same file and compare the two.
- **Your own game.** Play at [moserwerks.github.io/many-earths/play](https://moserwerks.github.io/many-earths/play/),
  hand seats to AI models if you like, and press "Download the game record" at the end. That file is a new
  episode waiting to happen.
- **Your own show.** Write your own template: a news bulletin, a sports broadcast, a nature documentary, a
  radio drama, a puppet show. Cast, length, style and language are yours.
- **Commercials and bumpers.** Make the breaks: ads for made-up products from the made-up countries, station
  idents, "previously on" recaps, trailers for the next game. Short pieces are a good way to try a new model.

### A commercial prompt to start with

Paste this into any model along with a game file:

```
Write a 10-second commercial from a made-up country in this game file. Deadpan and strange.
An invented product or public notice only: no real brands, people, places or songs.
Give the picture, the voice line and the sound.
```

Use any model. Run your own world. Make the episode, make the commercials. Tag it #ManyEarths.

First example: [the Ministry of Acceptable Moisture](examples/commercial-01-grok-softness.md), made by Grok.

## Six house rules, so it all feels like one universe

1. **Game facts come only from the file.** Invent the jokes and the commentary, never the results.
2. **Say it's made up and AI-written.** Every episode says so, on screen or in the description.
3. **No real people, countries or brands.** The world is fictional; keep the jokes and the ads fictional too.
4. **The bell rings only on a natural 20.** It's the show's one sacred sound.
5. **Credit the model and any human edits.** Viewers should know who and what made it.
6. **Name the game file by its fingerprint.** So anyone can find the same game and check it.

These are a request, not a lock. Once the files are out, we can't control what people make with them, and the
project does not check or endorse anyone's posts.

## Post it

Put this in the description, filled in:

    #ManyEarths
    One universe. Many models. Unlimited creators.
    Made-up world. AI-written.
    Model used: ____   Human edits: ____
    Game file: ____ (first 12 characters of the game file's SHA-256)

Add `#ManyEarthsG1` for game 1. For your own game, the fingerprint is the first 12 characters of
`sha256sum` of the downloaded file.

## How the numbers work

If your model reads the numbers itself, see [VERIFY.md](../docs/VERIFY.md): stored values are the real value
times 1,000,000 and some are too big for JavaScript to hold exactly.
