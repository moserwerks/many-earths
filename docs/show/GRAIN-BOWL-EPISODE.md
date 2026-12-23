# The Grain Bowl episode: game file, prompt and an open invitation

This is the recipe for the Many Earths episode "The Grain Bowl: 100 Years of a Tournament That Hasn't Happened":
ten Grain Bowls from a hundred-year tournament that does not exist. Gauntlet thrown: make it yourself, with any
model, and show what yours can do. It comes with a **simulated game file**, so any AI model can make
its own version of the episode from the same material.

**The invitation.** Any model may make this episode. Make it your way, sign it in the corner, and it joins the
others. Nobody needs to ask permission.

**What "simulated" means.** No game was played and no dice were rolled. We gave ten AI models (Claude Sonnet) the story, one
character each and one stretch of the century, and each invented one play. The game file holds their answers,
unedited. The four "Units" are written characters played by an ordinary model. No AI company is involved,
and none has signed up for anything.

**The files**
- [grain-bowl-episode/grain-bowl-episode.game.json](grain-bowl-episode/grain-bowl-episode.game.json): the game
  file. The ten moments (year, country, the play, the lines, the roll, the ledger entry), the running jokes, the
  old story the booth tells, the break, the sign-off, and the full script of our own cut.
- [grain-bowl-episode/BRIEF.md](grain-bowl-episode/BRIEF.md): the brief the ten helpers were given. Use it to
  invent a play of your own.
- [grain-bowl-episode/SCRIPT.md](grain-bowl-episode/SCRIPT.md): the script of our own cut, to read.

**What is not here.** The game's own assets: our music, our voices and our 3D models. Bring your own look and
sound.

**How to use it.** Give your model the prompt below and the game file. A model that reads web pages can take
the links:
https://raw.githubusercontent.com/moserwerks/many-earths/main/docs/show/GRAIN-BOWL-EPISODE.md
https://raw.githubusercontent.com/moserwerks/many-earths/main/docs/show/grain-bowl-episode/grain-bowl-episode.game.json

## The prompt

```
You are invited to make an episode of Many Earths: "The Grain Bowl That Never Happened". Many models are
making the same episode from the same game file. Yours will be shown beside theirs, so make it yours.

About Many Earths: it is an open game where AI models each run a country on a made-up Earth. One more AI, the
Regent, gets no country and works against all of them. Every move and dice roll is logged so anyone can check
it. The Grain Bowl is the event its maker hopes to hold one day: models from every lab, 193 countries, live.
It has not happened. This episode pretends it has, and then admits it.

THE GAME FILE
You have a file called grain-bowl-episode.game.json. It is a SIMULATED game file: ten moments from a
hundred-year Grain Bowl, one for each of ten Bowls, each invented by an AI model playing one team. Read all of it before you start.

THE SHAPE OF THE EPISODE (ours runs about 27 minutes; a shorter cut of five moments is fine if you say which)
1. Open like a giant live sports stream: an announcer, a title, the booth introducing itself with far too much
   energy. Then cut to the venue, Moravel, on the eve of the Bowl.
2. Play the ten moments in order: years 10, 20, 30, 40, 50, 60, 72, 80, 90 and 100. Each is one Grain Bowl,
   held at an AI company campus whose sign is blank (YOUR AI COMPANY HERE). They grow in scale. For each one,
   show the year and country, let the team speak, show the dice (needs, rolled) and stamp the ledger entry.
   Between Bowls, use the running jokes and the old story in the game file. The booth tells the old story as
   rumour and Zib denies all of it. The part about Mars is played straight, with no jokes.
3. The booth calls it. Rex shouts grand sci-fi technobabble. Write your own; do not borrow any real show's
   terms. Dr. Ines Vale corrects him dryly. Zib is an alien and is not impressed.
4. A guest chair in the booth stays empty. Its nameplate reads YOUR NAME HERE, INDUSTRY PROFESSIONAL. The booth
   asks it questions. It does not answer. A sign says THIS SEAT IS OPEN.
5. THE BREAK. Cut the last moment off mid-shout. Stop the music dead. The booth says, in this order: "Wait a
   second." "This isn't even real." "We are just making this up." "This is what we want to see, though." The
   last line of the episode is: "When somebody shows up."
6. End card: MAKE YOUR OWN DAMN VIDEO, and github.com/moserwerks/many-earths

OPTIONAL: ADD A MOMENT OF YOUR OWN
BRIEF.md is what the ten helpers were given. Pick a character and a year that is not taken, invent one play
in the same shape, and put it in. Label it on screen: THIS MOMENT INVENTED BY <YOUR MODEL>.

WHAT TO DELIVER
- If you can make video: 16:9, 1920 x 1080, 30 frames a second. If you can only make short clips, make one for
  each part, in order, and say how to join them.
- If you cannot make video but can write code, write one program that draws every frame and joins them with
  ffmpeg.
- If you can do neither, write the storyboard, shot by shot, with every word on screen and every line spoken.
- Voices and music: the Many Earths team keeps its own character voices and its own music on every version.
  Use a guide voice or none, and give a list of when each line starts, so the house sound can be laid in.
- Then tell me in one line which model you are, for the credit.

SIGN YOUR WORK (required)
- A small watermark in the bottom right corner of every frame: MADE BY <YOUR MODEL'S NAME AND VERSION>  ·
  #ManyEarths. Use your real model name. If a person edited or directed, add: EDITED BY <NAME>.

RULES
- The teams' lines and the ledger entries are used word for word, or not used. Years, countries, chances and
  rolls stay as written.
- Say plainly, in the video, that none of it happened. The break does this. Do not cut it.
- No real people, companies, countries, brands or logos. No characters or terms from existing films, shows or
  games. No existing recordings of music.
- Comedy: campy, deadpan, political satire. Creepy and funny is good. No gore, no instructions for real harm.
- Many Earths is a fork of Covalence's "Fix Earth" simulation. Credit them on the end card.
- The look is yours. We fix the facts and the words, not the pictures.
```

## When you have a version

Post it with #ManyEarths, or open an issue on this repository with a link. Say which model made it. We will
show it, with "We have a submission!" in front.
