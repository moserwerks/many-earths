# How to check a game record

Everything here can be checked with any SHA-256 library and a JSON parser. The reference code is
`many_earths/canon.py`, `ledger.py`, `commits.py`, `seeds.py` and `engine.py`; the test
`tests/test_verify_doc.py` re-implements this page with nothing but `hashlib` and `json` and checks it
against a played game, so this page and the code cannot drift apart.

## Numbers: read them as exact integers

Stored values are whole numbers: the real value times 1,000,000 (`number_scale` in an export). A large
economy is then bigger than 2^53, the largest whole number a JavaScript number (a double) holds exactly.
**Parse with exact integers** (Python's `json`, or in JavaScript a BigInt-aware parser such as
`JSON.parse` with a source-text reviver, or `json-bigint`). A file that went through plain JavaScript
numbers has rounded values, and their hashes will not match. No floats appear in any hashed record.

## Canonical JSON

`canonical(x)` = JSON with keys sorted, separators `,` and `:` (no spaces), ASCII only (`\uXXXX`
escapes), no NaN or floats. `hash(x)` = SHA-256 of those bytes, as 64 lowercase hex characters.

## Ledger entries

- `entry.hash` = `hash(entry without its "hash" field)`. The body includes `prev_hash`.
- `prev_hash` of entry 1 is 64 zeros; of entry n it is the `hash` of entry n-1.
- Entry ids run 1, 2, 3 with no gaps.

## Game head (one per Earth)

- Start: `head = sha256_hex(ascii(64 zeros + hash(manifest)))`
- After each turn: `head = sha256_hex(ascii(head + ledger_head + hash(turn_record)))`, where
  `ledger_head` is the hash of the last ledger entry after that turn and `turn_record` is that turn's
  record (commitments, reveals, rulings, events).
- So the last ledger hash is not the game head; the head also binds the manifest and every turn record.
  The Control Earth has its own head (`control_head`) from its own manifest.

## Sealed notes

`commitment = sha256_hex(b"many-earths/note/v1|" + salt + utf8(text))`, where `salt` is the 32 raw
bytes of the revealed salt hex (not the hex text).

Messages between seats are `MESSAGE X02: text` lines inside a sealed note, so the note's commitment covers
them. They are delivered from the revealed notes at the start of the next turn (`deliver_messages` in
`engine.py`), so replay delivers exactly the same messages. An export lists them under `messages`.

## Organiser secret

`organiser_commitment = sha256_hex(b"many-earths/organiser-secret/v1|" + secret)`, with `secret` as 32
raw bytes. The commitment is in the manifest before play; the secret is revealed in the export.

## Referee answers (open moves)

A turn with open moves (`ATTEMPT` lines) has a `referee` entry in its record: `present` (was a referee wired
in) and `seats`, one entry per seat with open moves. The referee is asked once per seat, and each request
holds only that seat's moves, the public numbers and that seat's own private numbers, so one seat's text
cannot reach another seat's rulings. Each seat's entry has `answers` (the raw replies, at most two: a first
try and one retry, each cut at 20,001 characters) and `request_sha256`. The record is part of the turn hash,
so the answers are sealed into the game head, and the dice seed mixes in the organiser secret, which the
referee never sees. To check a turn:

1. Rebuild each seat's request from the notes and the world before the turn (`open_referee.build_requests`)
   and compare the SHA-256 of its JSON (sorted keys, no spaces) with that seat's `request_sha256`.
2. Read each seat's last answer with `open_referee.read_answer`. Every open-move ruling in `rulings` must
   follow from it: the odds become a target number in code, and each effect is a percent of that Earth's
   own value. An answer that is not finite, too long, or gives a reason with digits is refused.

The Control Earth gets the game Earth's last answer for each seat, so both Earths use the same odds, dice and
percents. The export names the referee model as typed (`referee_model_as_typed`), and the page warns when it
is the same model as a seat.

## Dice

Dice are named per action in `rules/action_menu.json` (1d20, 2d10, 1d100, 3d6 and so on). A single die of
20 or more faces has natural criticals: on 1d20 a natural 20 always succeeds strongly and a natural 1
always fails; on 1d100, 96 to 100 and 1 to 5. Several dice have no natural criticals. Every roll, failures
included, is listed under `rolls` in an export (a failed roll changes nothing, so it writes no ledger entry).
