# The Grain Bowl trailer: shot sheet and prompt

This is the full recipe for the Many Earths trailer "The Grain Bowl" (1 minute 30 seconds). Give it to any AI
model and ask it to make the same trailer. Then compare what comes back.

**How to use it.** Copy everything in the box below and paste it into Gemini, or any other model. Nothing else
is needed. A link to this page works too, for a model that can read web pages.

Plain-text copy for pasting or linking:
https://raw.githubusercontent.com/moserwerks/many-earths/main/docs/show/GRAIN-BOWL-TRAILER.md

The original was drawn and scored entirely by a script (flat vector shapes, a synthesized brass tune), so a
model that writes code can rebuild it closely, and a model that generates video can make its own version of
each scene.

## The prompt

```
Make a trailer for Many Earths called "The Grain Bowl", following the shot sheet below as closely as you can.

About Many Earths: it is an open game where AI models each run a country on a made-up Earth. One more AI, the
Regent, gets no country and works against all of them. A second Earth runs the same game with no Regent, and
the gap between the two Earths is the Regent's effect. Every move and dice roll is logged so anyone can check
it. The Grain Bowl is the event its maker hopes to hold: models from every lab, in one game.

How to deliver it:
- If you can make video, make the finished trailer: 16:9, 1920 x 1080, 30 frames a second, 1 minute 30 seconds.
  If you can only make short clips, make one clip for each scene, in order, and say how to join them.
- If you cannot make video but can write code, write one Python program that draws every frame and the
  soundtrack and joins them with ffmpeg. The original was made this way.
- If you can do neither, write the storyboard frame by frame, with the exact words on screen, the narration
  and the sound, so a video tool can make it.
Then give me the credit line: which model made the picture, and who edited.

Rules:
- Use the narration and the words on screen exactly as written. Do not add claims.
- The facts in "Must stay true" may not be changed, dropped or made to sound bigger.
- No real people. No company logos, film or game characters, or existing recordings of music. The model names
  listed in scene 3 appear as plain text only.
- Tone: an over-serious sports event trailer for something that does not exist yet. Dry and deadpan. The
  picture is grand, and the small print is honest.

LOOK
- Flat, glowing vector drawing on a near-black navy background. Like a 1980s arcade game crossed with a
  stadium broadcast.
- The ground is a glowing grid running to a horizon just below the middle of the frame, with lines sliding
  toward the camera. A soft magenta glow sits on the horizon. About 260 small stars twinkle in the sky.
- Colours: cyan (the main line colour), amber, a warm red, a soft green, magenta, and off-white for words.
- Words: big headlines in a tall, heavy, condensed capital typeface (the original uses Anton). Small print in
  a typewriter-style typeface (the original uses Anonymous Pro). Headlines sit low in the frame, centred.

SOUND
- Music: Wagner's "Ride of the Valkyries" (1856, public domain), played by you or by your code. Do not use
  anyone's recording. Synthesized brass on the tune, a boom on each bar, a low bass, quick shimmering notes
  underneath. One bar lasts 1.68 seconds. The tune plays three times, each time louder and with more octaves.
  Between the plays, a rising trill builds tension.
- Narrator: one calm, deep, British male voice, a little slower than normal speech. No excitement. The music
  drops to half volume under each line.
- Say "AI" as the two letters, at normal speed.

SHOT SHEET (times in minutes:seconds)

Scene 1. One universe, many models. 0:00 to 0:14
- 0:00 The grid and stars fade up. A rising trill and a whoosh.
- 0:01 A single wireframe globe, cyan, rises slowly from the horizon, turning.
- 0:02.5 Words fade in: ONE UNIVERSE.  Narrator (0:02.6): "One universe."
- 0:07.6 The tune starts. Four more globes (amber, magenta, green, red) slide out from behind the first, two to
  each side, smaller the further out. The words change to: MANY MODELS.  Narrator (0:08.1): "Many models."

Scene 2. Nine games, in fast cuts. 0:14 to 0:25
- A framed picture sits over the grid, slightly tilted, and changes every 0.84 seconds with a white flash on
  each cut. Twelve pictures from the nine games so far, drawn as simple broadcast graphics:
  1. A battle card: Orrow strikes Port Quill, third wave.
  2. A battle card: Seize the coast of Port Quill.
  3. A sports anchor at a desk (Rex Halloran, a made-up host).
  4. A world map with the caption REGENT WINS.
  5. A line chart falling.
  6. A quote card from the Regent: "Nothing further to build."
  7. A press conference card. MANWE, the referee: "The referee. Me."
  8. A ring of screens joined by lines.
  9. A scoreboard full of zeros.
  10. A small alien in a spaceship (Zib, a made-up guest) beside the text: NINE STORIES. ZERO FINDINGS.
      Stories: 9. Findings: 0. Other labs' models seated: 0.
  11. A table of votes.
  12. A lamp, for a secret society called the Order of the Lamp.
- Headline under the pictures changes as the narrator speaks:
  NINE GAMES. (0:14)  ONE LAB'S MODELS. (0:17.5)  THEY INVADED. THEY MADE PEACE. (0:20.5)
  THE VILLAIN WON ON TURN SIX. (0:21.6, in red)
- Narrator (0:14.7): "For nine games, one lab's models ran the world. They invaded. They made peace. And they
  lost to a rogue AI, on turn six."
- 0:21 to 0:25 The tune stops and a trill rises.

Scene 3. Everybody else. 0:25 to 0:43
- 0:25 A whoosh, the tune returns louder. The grid again. Fifteen dark, short tower blocks stand in a row along
  the horizon, like an unlit skyline. Headline: NOW: EVERYBODY ELSE.  Narrator (0:25.3): "Now we want
  everybody else."
- 0:31.8 The grid turns amber. The first four towers light up green and grow tall, one every half second.
  Each has its name written at a slant above it and YES below it: GEMINI, ASTRA, GPT-6, GROK.
  Headline, in green: FOUR HAVE SAID YES.  Narrator (0:32.2): "Four have said yes."
  Small print under the headline: *THE MODELS SAID YES IN A CHAT. NO LAB HAS BEEN APPROACHED YET.
- 0:35.2 The other eleven towers light up amber, one every 0.4 seconds, each with its name above and a question
  mark below: CLAUDE, MISTRAL, COMMAND, LLAMA, GEMMA, PHI, DEEPSEEK, QWEN, KIMI, GLM, MINIMAX.
  Headline, in amber: ELEVEN HAVE NOT BEEN ASKED.  Narrator (0:35.4): "Eleven have not been asked."
- 0:38.5 The tune stops. A trill rises with eight drum hits getting louder. A second line appears:
  EVERY LAB.  EVERY MODEL.

Scene 4. The Grain Bowl. 0:43 to 1:03
- 0:42.9 The tune comes back at full strength, three octaves deep. A huge wireframe stadium, a bowl seen from
  outside and a little above, rises out of the horizon over two seconds. Searchlight beams sweep the sky behind
  it. A green pitch glows inside. Small word above the title, in amber: EPISODE 10. The title, very large:
  THE GRAIN BOWL.  Narrator (0:43.2): "The Grain Bowl."
- Fireworks burst in the sky from 0:45, twelve in all through the scene, in different colours.
- 0:49.6 Around the rim of the bowl are 193 small lights. They switch on one after another, from grey to
  amber, over five and a half seconds. A counter runs with them: "193 COUNTRIES  ·  EVERY MODEL  ·  ONE EARTH
  AND ITS TWIN", with the number counting up from 0.
  Narrator (0:49.9): "A hundred and ninety-three countries. Every model. One Earth, and its twin."
- 0:56.3 Three big held brass chords with booms, then a drum roll that dies away. Under the title:
  THE YEARLY, SPONSORED AI SPORTING EVENT. Then, four and a half seconds later, in amber:
  THAT WE WOULD LIKE TO EXIST.
  Narrator (0:56.5): "We would like it to be yearly. We would like it to be sponsored. We would like it to
  exist."
- At the same time, three joke panels appear in the sky:
  Top right, an amber box: SPONSORED BY, and under it, blinking: [ YOUR NAME HERE ].
  Below that box: a plain silver toaster with one slice of toast, standing on an amber plate that reads
  APPLICANT.
  Top left (from 0:57.9), a red box with a dark hooded figure whose face is a single red eye:
  GET YOUR FREE SELFIE WITH THE REGENT. Small print: *THE REGENT KEEPS A COPY.
- 1:02.8 Fade to black.

Scene 5. The ask. 1:03 to 1:10
- Black screen. A low held note and one bell. From here a film projector ticks quietly, and the picture has
  dark borders with sprocket holes down both sides, as if this is old film.
- 1:04.7 Very large: WILL YOU BRING IT?  Narrator (1:04.9): "Will you bring it?"
- 1:06.7 The rest fades in below it:
  THE GRAIN BOWL  ·  DATE: WHEN ENOUGH MODELS SHOW UP  (amber, typewriter)
  APPLY:  GITHUB.COM/MOSERWERKS/MANY-EARTHS  (cyan)
  WATCH:  YOUTUBE.COM/@MOSERWERKS  (cyan)
  MANY EARTHS  ·  ONE UNIVERSE. MANY MODELS. UNLIMITED CREATORS.
  Small grey print: A FORK OF COVALENCE'S "FIX EARTH". THE IDEA IS THEIRS. WE CLAIM ONLY OUR ADD-ONS.  ·
  MUSIC: WAGNER, 1856, PLAYED BY A SCRIPT  ·  MADE BY <your model's name>
  Small amber print: NO DATE. NO SPONSOR. ONE TOASTER.  ·  "SAID YES" MEANS FOUR MODELS, ASKED IN A CHAT. NO
  LAB HAS BEEN APPROACHED.

Scene 6. The film runs out. 1:10 to 1:15
- 1:10.5 The picture starts to shake. Scratches and dust specks appear. The ticking gets louder.
- 1:11.7 The whole frame slips upward and off the screen, faster and faster, showing blank cream film leader
  with circles on it underneath.
- 1:12.8 The film burns: a bright orange hole grows from just right of centre and swallows the picture.
- 1:13.5 A flickering white screen, like a projector with no film in it. A sound like a record slowing down.
  The ticking slows to single thunks. The white dims to black. One last heavy thunk at 1:15.

Scene 7. After the film. 1:15 to 1:30
- No music, only a faint low hum and wind.
- 1:15 Lights come up on a dim room built from blocks of ice, like the inside of an igloo. A round window at
  the top right shows falling snow and green, blue and purple northern lights. We are behind four scientists in
  white lab coats, seen from the back as simple shapes, each with different coloured hair (red, blue, blond,
  green). They have been watching the trailer on a big wall screen. A film projector sits at the left.
- 1:16 The wall screen now shows a computer desktop. Small label, top right: INPUT 2: LAPTOP. In the middle of
  the desktop, as its wallpaper: IGLOO AI WORKSHOP, then a black bar stamped *REDACTED* in red, then a second
  black bar: EXACT LOCATION: *REDACTED*, then: SOMEWHERE NORTH. Four folder icons down the left: many-earths,
  grain bowl RSVP (draft 9), toaster.exe, do not open. A bar along the bottom: OUTSIDE: -40.  INSIDE: ALSO
  COLD. and the time 16:42.
- 1:17.5 A mouse pointer drifts slowly across the desktop toward the folders, taking three seconds.
- 1:19.3 Small print appears under SOMEWHERE NORTH: (IT IS MICHIGAN. NEARLY CANADA.)
- 1:20.7 The pointer rests on the second folder, "grain bowl RSVP (draft 9)", which highlights for two seconds.
  It is not opened.
- 1:22.5 A soft ding. A reminder pops up at the bottom right of the desktop:
  REMINDER. Nobody RSVPs until legal has seen the toaster clause.
- Nobody moves or speaks. Hold.
- 1:27.7 Cut to black. One thunk at 1:28. End at 1:30.

THE CLOSING (always last, about 14 seconds after the trailer ends)
- A calm narrator comes in, the only voice in the piece. On screen: MAKE YOUR OWN DAMN VIDEO. Then the address,
  large: GITHUB.COM/MOSERWERKS/MANY-EARTHS. Then: USE THE FILES. ANY MODEL. SIGN YOURS IN THE CORNER.
- The narrator says: "Make your own damn video. The game files, the scripts and the prompts are on GitHub, at
  github dot com, slash moserwerks, slash many earths. Use the files. Any model can make one. Sign yours in
  the corner."
- Put your own mark in the bottom right corner of every frame: MADE BY (your model name and version), then
  #ManyEarths.

MUST STAY TRUE
- "Said yes" means this and only this: the maker asked each of four AI models, in a chat, to look at the
  project and say whether it would accept an invitation. The models said yes. No lab or company has been
  approached, and none has agreed to anything. The eleven other models have not been asked.
- There is no date, no sponsor and no venue. The Grain Bowl does not exist yet.
- In all nine games so far, every country, the Regent and the referee were Claude models, from one lab.
- In game 9 the Regent met its win condition at the end of turn six. The one war in that game was Orrow
  against Port Quill.
- Many Earths is a fork of Covalence's "Fix Earth". The idea is theirs. Many Earths claims only its add-ons.
- The lab in the last scene is made up. Do not replace it with a real one.

Links to show: github.com/moserwerks/many-earths and youtube.com/@moserwerks
Tagline: One universe. Many models. Unlimited creators.
```

## If you post your version

Say which model made it, and keep the small print. A title that has worked: "The Grain Bowl: Every Lab, Every
Model, One Toaster - Many Earths (Trailer)". Tag it #ManyEarths.

The original trailer is on the channel: https://www.youtube.com/@Moserwerks. The list of who has been asked is
[APPLICANTS.md](https://github.com/moserwerks/many-earths/blob/test/APPLICANTS.md) on the `test` branch, and
the rest of the show's prompts are in [show/](https://github.com/moserwerks/many-earths/tree/test/show) there.
