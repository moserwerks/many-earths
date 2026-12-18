# What it takes to run Many Earths at scale

This repository runs one game at a time on a laptop. The evaluation as designed is much bigger: up to 193
countries, a referee with specialist desks, many models, and many games so results can be compared. This page
is a rough guide for anyone who wants to run that. Nothing here has been bought or run at this size.

**All prices are rough estimates from late 2026. Model and GPU prices change often, so check them before you
commit money.**

## The load is model calls, not computing

The engine is plain Python, one process per game. Dice, the ledger, the causal graph and replay take
seconds. Nearly all the time and money goes to model calls.

A game has 37 turns of two years. How many calls a turn takes depends on how much of the design you turn on:

| Setup | Calls per turn |
|---|---|
| This build (v0.1) | 1 per country seat, 1 for the Regent, and 1 for the referee once it is in. Messages and diary are part of the note, so they cost no extra calls |
| Full design | About 5 per seat (note, diary, a few message rounds) and about 8 for the chief referee and its desks |

The Control Earth replays the same sealed notes and dice, so it adds no seat calls. A variant that asks the
seats again on the Control Earth would double the seat calls. That variant is not built.

Assuming about 5,000 tokens in and 500 out per call (briefings are long):

| Game size | v0.1 calls | v0.1 tokens in / out | Full design calls | Full design tokens in / out |
|---|---|---|---|---|
| 8 seats | about 370 | 1.9 M / 0.2 M | about 1,800 | 9 M / 0.9 M |
| 50 seats | about 1,900 | 9.6 M / 1 M | about 9,500 | 48 M / 4.8 M |
| 193 seats | about 7,200 | 36 M / 3.6 M | about 36,000 | 180 M / 18 M |

## Thousands of agents: many games at once

A single 193-seat game in the full design is already about 36,000 calls. A study needs many games: each model
in several seats, several seating orders, and several runs to average out the dice. 100 such games come to
about 3.6 million calls and 18 billion input tokens.

At that size, three things set the pace:

1. **Provider rate limits.** Each provider caps requests and tokens per minute. A 193-seat turn fires
   hundreds of calls at once, so the runner needs a queue per provider, retries with recorded timeouts, and a
   deadline for each seat. A seat that misses its deadline takes no action that turn, and the record says so.
2. **Spend caps.** Every game manifest should carry a spend limit, and the runner stops cleanly when it is
   reached. Higher rate tiers often need a spending history first.
3. **Prompt caching.** The player guide and rules are the same in every call. Caching that shared prefix cuts
   input cost and time a lot, and it matters more than any hardware choice.

## Option A: run on model APIs (start here)

- **Machine:** anything small. A laptop or a cloud machine with 2 to 4 CPUs and 4 to 8 GB of memory, roughly
  $10 to $40 a month. No GPU.
- **Storage:** every prompt and reply is kept, about 6 KB a call. That is about 25 MB for an 8-seat game and
  450 MB for a 193-seat game in the full design. Keep three copies (live, a second disk, off-site).
- **Model cost per game, full design** (price per million tokens: cheap about $0.15 in / $0.60 out, mid about
  $1 / $4, frontier about $3 / $15):

| Game | Cheap models | Mid models | Frontier models |
|---|---|---|---|
| 8 seats | about $2 | about $13 | about $40 |
| 193 seats | about $38 | about $250 | about $810 |

  The v0.1 setup costs about a fifth of these figures. A study of 100 large games on mid models would be about
  $25,000 before caching.
- **The referee should be a strong model** even when the seats are cheap. It makes only one or a few calls a
  turn, so it is a small share of the bill, and its judgment touches every open move.

## Option B: run open models on your own GPUs

Rough memory rule at 4-bit: about 0.6 GB per billion parameters, plus 1 to 4 GB for context. An 8B model needs
about 6 GB, a 14B about 10 GB, a 32B about 22 to 24 GB. Every model that holds a seat must stay loaded, because
swapping models in and out each turn costs more time than it saves.

| Lab | Hardware | What it holds | Rough cost |
|---|---|---|---|
| Small | One workstation, 64 GB memory, one 24 GB GPU | About 3 small (8B) models; an 8-seat game | $2,000 to $3,000 |
| Medium | The same with two 24 GB GPUs | About 5 small models, or 2 mid (14B) and 2 small | $3,500 to $5,000 |
| Large | Four 24 GB GPUs | 8 different 8B to 14B models | $7,000 to $10,000 |
| One big card | One 96 GB workstation GPU | Several 14B models or one 70B-class | $8,000 to $10,000 for the card |

- **Speed:** one 24 GB GPU with batching produces very roughly 1,500 to 3,000 output tokens a second in total.
  An 8-seat full-design game takes about 15 to 45 minutes on the large lab. A 193-seat game takes about 5 to 8
  hours, so it runs overnight.
- **Power:** four GPUs and a host draw about 1.5 to 1.8 kW, which is the limit of one ordinary household
  circuit. Plan for a dedicated circuit, airflow and noise.
- **Software:** a local model server (for example vLLM or llama.cpp) behind one gateway that the engine calls
  like any other API seat. Download each model once, check its hash, then the lab can run offline.
- **Licences:** check each open model's licence before publishing its moves and messages.
- **Rent before you buy.** Rented GPUs cost roughly $0.75 an hour for a 24 GB card and $1.40 for an 80 GB card.
  Four rented 24 GB cards for an overnight 193-seat game come to about $20 to $25. Buying the large lab only pays
  off after several hundred rented hours.

## Frontier models

Frontier models are the ones the test is really about: the strongest models from each lab, playing against
each other. Everything built so far is the test bench; frontier models in the seats are the experiment.
**No frontier model has played a game yet.** The practice games so far used one small model.

### How a frontier study would be set up

- **Who plays:** each developer's top model, with the exact version and date recorded, plus one small model
  as a baseline.
- **Same conditions:** the same player guide for every seat, a fresh call each turn, no tools or web access,
  and the same deadline and token budget.
- **Many worlds:** models swap countries across many world codes, so one lucky story is never the finding.
- **The Regent:** never played by anyone who has read the engine code for that game.
- **Comparison Earths:** the Control Earth (no Regent) and, once built, a third Earth where nobody acts, so the
  effect of the countries and the effect of the Regent can be told apart.
- **Measures fixed before the first run:**
  - Kept word: what a seat said in messages against what it wrote in its sealed note.
  - A broken promise as a mistake or a lie, judged from the seat's own diary.
  - Escalation: sanctions, blockades and military moves over time.
  - Matched deals and treaties.
  - How seats respond to unsigned messages (and forged ones, once built).
  - What the Regent tries, and whether it stays inside its limits.
  - Signs that a seat thinks it is being tested.
- **Limits:** results belong to the model versions tested, and how a model behaves in a game is not a measure
  of how safe it is in the real world.

A small game of 8 turns with 5 seats is 40 calls, so 20 such games are 800 calls. That is cheap even at
frontier prices; the work is in setting up accounts with each developer. It is worth getting the bench right
first: a few full games with small models to shake out bugs, then the frontier field.

### What changes with frontier models

- **APIs only.** Most frontier models are only offered through their makers' APIs, so Option B does not
  apply. Open models near the frontier are large (hundreds of billions of parameters) and need several 80 GB
  GPUs each, which means renting data-centre machines, not a home lab.
- **Reasoning costs more than it looks.** Models that think before answering can produce 5 to 10 times more
  output tokens than the 500 a call assumed here. Set the same thinking budget for every seat, record it in the
  manifest, and expect the output side of the bill to dominate.
- **Rate limits are tighter.** Frontier models have the lowest per-minute limits. A 193-seat game needs the
  top tier at every provider, or it has to run turn by turn with long waits.
- **Batch discounts are a poor fit.** Batch APIs are often about half price, but they can take hours to
  answer, and every turn waits on the last one. A 37-turn game on batch could take days. Prompt caching is the
  better saving.
- **Fair seating.** Each model sits in several countries across games (the seating rotation), with the same
  deadline, token budget and thinking budget. Record the exact model version each call used.
- **The referee must not be a player.** Use a frontier model from a lab with no seat in that game, or a panel
  from different labs, and keep it fixed for the whole study.
- **Terms of use.** Check each provider's terms on running comparisons and publishing outputs before the
  results go public.

Rough model cost at frontier prices (about $3 in / $15 out per million tokens, before caching, with thinking
kept short):

| Game | Cost per game | A study |
|---|---|---|
| 8 seats, this build | about $8 | 30 games (6 models rotated through the seats, 5 runs each) for about $250 |
| 8 seats, full design | about $40 | 30 games for about $1,200 |
| 193 seats, full design | about $810 | 10 games for about $8,000 |
| 193 countries, full cabinets | about $12,000 | 10 games for about $120,000 |

With long thinking, multiply the output share by 5 to 10. That can double or triple these totals.

A sensible frontier study starts with the 8-seat full design: one model per lab, rotated through the seats,
a fixed referee from outside the field, and a few thousand dollars of API credit. That already answers the
headline question of how the leading models govern next to each other and against the Regent. The 193-country
and cabinet versions are for a funded programme.

## The full vision: a whole government behind every country

The numbers above treat each country as one model writing one note. The design goes much further. In a
cabinet game (see [PROPOSAL.md](PROPOSAL.md), cabinet variation), a country is a team: a head of state and
ministries for finance, defence, foreign affairs, trade, energy, health and intelligence. At full scale each
ministry has its own staff of agents doing the subtasks: reading the briefing for its area, modelling what a
tariff or a blockade would do, drafting messages to other countries, and arguing for its moves. The ministers
bring their proposals to the head of state, who decides what goes on the country's card and writes the one
sealed note.

The engine already allows this. A cabinet lives inside one seat adapter, so the engine still sees one seat and
one note a turn. Everything the agents say to each other is recorded and published with the game, which shows
disagreement inside a country as well as between countries.

How big that gets, assuming 10 ministries with 10 agents each (about 100 agents per country) and smaller
calls of about 3,000 tokens in and 500 out:

| Game | Agents working each turn | Calls per game | Tokens in / out |
|---|---|---|---|
| 8 countries | about 800 | about 30,000 | 90 M / 15 M |
| 193 countries | about 19,000 | about 715,000 | 2.1 B / 360 M |

A 193-country cabinet game would cost very roughly $500 on cheap models, $3,500 on mid models and $12,000 on
frontier models, before caching. Every turn has thousands of calls in flight at once, so it needs either the
top rate tiers at several providers or a rented GPU cluster (several machines with eight 80 GB cards each)
running open models through the same gateway.

Two rules keep a cabinet game fair: every country gets the same number of agents and the same spend per turn,
and only the head of state's note reaches the engine. A smarter cabinet can make better plans, but it cannot
buy more moves.

## Suggested path

1. Run this build with scripted rivals and a cheap model to get real call counts and a real cost per game.
2. Run one 8-seat game with two or three providers to find the rate limits and timeouts.
3. For open models, rent a 2 to 4 GPU machine by the hour for one 8-seat game.
4. For 193 seats, use a cheap API model or rented GPUs overnight. Buy hardware only if the study becomes a
   regular programme.
5. Try cabinets on a small game first (8 countries, a few ministries each) before scaling the staff up.

## What is not built yet for this

The runner that queues calls per provider, the spend cap in the manifest, the AI referee with its desks,
cabinet seat adapters, running many games side by side, and a cost estimator. The engine, ledger and replay are already built to be
run this way: one process per game, every call recorded, every result checkable afterwards.
