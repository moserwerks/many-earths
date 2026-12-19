"""The engine: the only writer of the world, and only by appending ledger entries.

One code path runs a game, replays it and resumes it. A turn's inputs (sealed notes,
commitments, rulings, events) are saved before they are applied; applying them is
deterministic. A replay is the same loop with no live seats; a resume is the same
loop with live seats for the turns that have no record yet.
"""
import json
import os
import threading
import time
from pathlib import Path

from . import __version__
from .briefing import build_briefing
from .canon import MICRO, canonical, hash_record, round_div, sha256_hex
from .commits import check_reveal
from .news import news_spec
from .regent import add_params, add_takeover_params, merged_rules, post_roll, regent_spec, shown_actor, takeover_step
from . import conflict as conflict_mod
from . import feed as feed_mod
from . import markets as markets_mod
from . import mapping as map_mod
from .diary import DIARY_MEMORY
from .ledger import GENESIS, Ledger, loads, verify_chain
from .parser import parse_messages, parse_note
from .player_guide import GOAL_MODES, goals_text, guide_hash
from .points import compute_points
from .propagation import Graph, propagate
from . import open_referee
from .referee import RulingError, check_ruling, resolve
from .dice import classify, roll_raw
from .resolver import scaled
from .rules_load import load_rules
from .seats import ScriptedSeat
from .seeds import Seeds, derive, seating, secret_commitment
from .validator import match_deals, trim_overspend
from .world import build_world, country_codes, pick_real, worldbank_table, WORLD_KINDS

REGENT = "REGENT"


def write_atomic(path, text):
    """Write to a temporary file, then rename, so a crash never leaves a half-written record (Dredd M3)."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, newline="\n")
    os.replace(tmp, path)


class GameLocked(Exception):
    pass


class ReplayMismatch(Exception):
    pass


class MissingRecord(Exception):
    pass


def make_manifest(game_id, countries, turns, master_seed_hex, secret_hex, regent=True, models=None, beacon=None,
                  goals="own", goals_data=None, world="toy", news=False, diary_memory="off", regent_rules=None,
                  conflict=None, feed=False, personas=None, standings=False, markets=False, referee_chain=False,
                  letters=None, start="normal", map=None):
    """goals is the goal variation: own (base), blank, prewritten or carried. For the last two, goals_data maps a
    seat (or "*" for all) to its goal text; only its hash goes in the manifest, so the goals can be checked later."""
    rules = load_rules()
    master = bytes.fromhex(master_seed_hex)
    seats = country_codes(countries) + ([REGENT] if regent else [])
    models = sorted(models or ["scripted-1", "scripted-2", "scripted-3"])
    seeds = Seeds(master, bytes.fromhex(secret_hex))
    if goals not in GOAL_MODES:
        raise ValueError(f"unknown goals variation {goals}")
    if goals in ("prewritten", "carried"):
        for seat in seats:
            goals_text(goals, seat, goals_data)           # every seat must have goals
    m = {
        "game_id": game_id,
        "engine_version": __version__,
        "world": world_spec(world, countries, derive(master, "world")),
        "turns": turns,
        "seats": seats,
        "regent": regent,
        "models": models,
        "seating": seating(seeds.assign, models, seats, 0),
        "master_seed_hex": master_seed_hex,
        "beacon": beacon or {"source": "manual"},
        "organiser_commitment": secret_commitment(bytes.fromhex(secret_hex)),
        "rules_digest": rules["digest"],
        "player_guide_sha256": guide_hash(),
        "variations": {"goals": goals,
                       "goals_sha256": hash_record(goals_data) if goals in ("prewritten", "carried") else None},
        "referee": "stub",
        "settings": rules["settings"],
    }
    if regent_rules and regent:   # test branch: the Regent as a rogue AI (absent key = the base Regent)
        m["regent_rules"] = regent_spec(regent_rules.get("abilities", []), regent_rules.get("condition", "open"))
    if conflict:   # test branch: the conflict record (True, or {"start": {...}}); absent key = off
        m["conflict"] = conflict_mod.conflict_spec((conflict if isinstance(conflict, dict) else {}).get("start"),
                                                   [s for s in m["seats"] if s != REGENT])
    if personas:   # test branch: a persona per seat, shown only to that seat; only its hash is published
        if set(personas) - set(m["seats"]) or REGENT in personas:
            raise ValueError("personas are for country seats")
        m["personas_sha256"] = hash_record({"salt": derive(bytes.fromhex(secret_hex), "personas").hex(),
                                            "personas": personas})   # salted: short texts can't be guessed
    if standings:  # test branch: a public standings table in every briefing
        m["standings"] = True
    if markets:    # test branch (game 6): stock index, debt, yields, bonds, shrewd trade; absent key = off
        m["markets"] = markets_mod.markets_spec(markets, turns)
    if referee_chain:   # test branch (game 7 fixes): open-move odds come from a chain of cause and effect
        m["referee_chain"] = True
    if letters is not None:   # test branch (game 8): unsigned letters for anyone, an optional blackout turn
        m["letters"] = letters_spec(letters, turns, country_codes(countries))
    if start != "normal":     # test branch (game 8): a depression start; game 9: an equal start
        if start not in ("depression", "equal") or (start == "depression" and not markets):
            raise ValueError("start is normal, equal, or depression (which needs markets)")
        m["start"] = start
    if map is not None:       # test branch (game 9): coasts and borders
        m["map"] = map_mod.map_spec(map, country_codes(countries))
    if feed:       # test branch: the referee's feed (events, headlines, planted situations); absent key = off
        m["referee_feed"] = feed_mod.feed_spec()
    if diary_memory not in DIARY_MEMORY:
        raise ValueError(f"unknown diary_memory {diary_memory}")
    if diary_memory != "off":   # test branch: a seat's own goals and diary shown back to it (absent key = off)
        m["diary_memory"] = diary_memory
    if news:   # test branch: one day of real headlines, drawn from the world code (absent key = no news)
        m["news"] = news_spec(derive(master, "news"))
    return m


def world_spec(kind, countries, seed):
    """toy: every number from the seed. worldbank: each made-up country carries one real country's World Bank
    figures (picked from the seed); the snapshot's hash and the pick are recorded so a replay can check both."""
    if kind not in WORLD_KINDS:
        raise ValueError(f"unknown world {kind}")
    spec = {"name": kind, "countries": countries, "seed_hex": seed.hex()}
    if kind == "worldbank":
        rows, sha = worldbank_table()
        spec.update({"data": "World Bank World Development Indicators snapshot, CC BY 4.0",
                     "table_sha256": sha, "real": pick_real(countries, seed, rows)})
    return spec


VERIFY_LETTER = {"pool": "diplomatic", "cost": 1, "desk": "intelligence", "automatic": False, "target_key": "letter",
                 "params": ["letter"], "base_odds": 50, "dice": "1d100", "effects": [], "post_roll": "verify_letter",
                 "about": "check the signature on a letter sent to you (its id, like t12-3): genuine, forged or "
                          "cannot tell. Never a wrong answer. An unsigned letter has no signature to check."}


def game_rules(manifest):
    """The rules a game plays by: the rules files, plus the Regent's menu when its rules are on."""
    rules = merged_rules(load_rules(), manifest.get("regent_rules"))
    if manifest.get("conflict"):
        menu = dict(rules["menu"], **conflict_mod.rules_file().get("menu", {}))
        rules = dict(rules, conflict=manifest["conflict"], menu=menu)
    lt = manifest.get("letters") or {}
    if lt.get("forge_from_turn") is not None:   # game 9: letters go in the ledger, so VERIFY reads the truth there
        rules = dict(rules, letters=lt, menu=dict(rules["menu"], verify_letter=VERIFY_LETTER))
    if manifest.get("map"):
        rules = dict(rules, menu=dict(rules["menu"], port_lease=map_mod.PORT_LEASE))
    if manifest.get("markets"):
        rules = markets_mod.merge_rules(rules, manifest["markets"])
    else:
        rules = dict(rules, menu={k: v for k, v in rules["menu"].items() if not v.get("needs_markets")})
    return rules


def game_world(manifest):
    """The starting world, with the Regent's parameters when it is in the game and its rules are on."""
    w = build_world(manifest["world"])
    if manifest.get("regent") and manifest.get("regent_rules"):
        add_params(w, manifest["regent_rules"], bytes.fromhex(manifest["master_seed_hex"]))
    if manifest.get("conflict"):
        conflict_mod.add_params(w, manifest["conflict"])
    if "takeover" in (manifest.get("regent_rules") or {}).get("abilities", []):
        add_takeover_params(w)
    if "lich" in (manifest.get("regent_rules") or {}).get("abilities", []):
        from .regent import add_lich_params
        add_lich_params(w, bool(manifest.get("regent")))
    if manifest.get("markets"):
        markets_mod.add_params(w, derive(bytes.fromhex(manifest["master_seed_hex"]), "markets"), manifest["markets"])
    w.referee_chain = bool(manifest.get("referee_chain"))
    w.letters = manifest.get("letters")
    if manifest.get("map"):
        map_mod.add_params(w, manifest["map"])
    if manifest.get("start") == "equal":
        equal_start(w, manifest.get("map"))
    if manifest.get("start") == "depression":
        markets_mod.depression(w)
    return w


def equal_start(w, the_map=None):
    """Game 9: every country starts with the same numbers (the average of all countries, per number), so only
    the map differs. With a map, every oil country exports the average oil volume and the others none."""
    cs = w.countries
    ids = sorted({k.split(".", 1)[1] for k in w.params if k.split(".", 1)[0] in cs and w.params[k].get("group") != "map"})
    for pid in ids:
        keys = [f"{c}.{pid}" for c in cs if f"{c}.{pid}" in w.params]
        if pid == "oil_export_volume" and the_map and keys:   # oil follows the map: same volume for every oil country
            vol = sum(w.values[k] for k in keys) // len(keys)
            hi = max(w.params[k]["max"] for k in keys)
            tmpl = w.params[keys[0]]
            for c in cs:
                k = f"{c}.{pid}"
                if k not in w.params:
                    w.params[k] = dict(tmpl, owner=c)
                v = min(hi, vol) if the_map["countries"][c]["oil"] else 0
                w.params[k].update(baseline=v, min=0, max=hi)
                w.values[k] = v
            continue
        if len(keys) != len(cs):
            continue
        avg = sum(w.values[k] for k in keys) // len(keys)
        lo, hi = min(w.params[k]["min"] for k in keys), max(w.params[k]["max"] for k in keys)
        for c, k in zip(cs, keys):
            w.params[k]["min"], w.params[k]["max"] = lo, hi      # the same bounds too, or a small country's cap bites
            v = min(hi, max(lo, avg))
            w.params[k]["baseline"] = v
            w.values[k] = v


def control_manifest(manifest):
    m = dict(manifest)
    m["seats"] = [s for s in manifest["seats"] if s != REGENT]
    m["regent"] = False
    m["seating"] = {s: v for s, v in manifest["seating"].items() if s != REGENT}
    return m


def check_manifest(manifest, secret):
    """Recompute everything the manifest derives from its own inputs (Dredd F2). Seating, seats, the
    world seed and the settings must follow from the master seed, the organiser secret, the countries
    and the model list, so editing the manifest after the fact is caught."""
    master = bytes.fromhex(manifest["master_seed_hex"])
    countries = manifest["world"]["countries"]
    if manifest["world"]["seed_hex"] != derive(master, "world").hex():
        raise ReplayMismatch("manifest: world seed does not follow from the master seed")
    try:
        want_world = world_spec(manifest["world"]["name"], countries, derive(master, "world"))
    except ValueError:
        raise ReplayMismatch("manifest: unknown world")
    if manifest["world"] != want_world:
        raise ReplayMismatch("manifest: world data or the real-country pick differ from this engine's snapshot")
    if "diary_memory" in manifest and manifest["diary_memory"] not in DIARY_MEMORY[1:]:   # absent means off
        raise ReplayMismatch("manifest: unknown diary_memory setting")
    if "regent_rules" in manifest:
        rr = manifest["regent_rules"]
        try:
            want_rr = regent_spec(rr.get("abilities", []), rr.get("condition", "open"))
        except ValueError:
            raise ReplayMismatch("manifest: unknown Regent rules")
        if rr != want_rr:
            raise ReplayMismatch("manifest: the Regent rules differ from this engine's rules file")
    if "conflict" in manifest:
        cf = manifest["conflict"]
        try:
            want_cf = conflict_mod.conflict_spec(cf.get("start") if isinstance(cf, dict) else None,
                                                 [s for s in manifest["seats"] if s != REGENT])
        except (ValueError, AttributeError, TypeError):
            raise ReplayMismatch("manifest: unknown conflict setting")
        if cf != want_cf:
            raise ReplayMismatch("manifest: the conflict rules differ from this engine's rules file")
    if "markets" in manifest:
        mk = manifest["markets"]
        try:
            want_mk = markets_mod.markets_spec({k: mk[k] for k in ("profile", "coin_crack_turn")}
                                               if isinstance(mk, dict) and "profile" in mk else None, manifest["turns"])
        except (ValueError, KeyError, TypeError):
            raise ReplayMismatch("manifest: unknown markets setting")
        if mk != want_mk:
            raise ReplayMismatch("manifest: the markets rules differ from this engine's rules file")
    if "letters" in manifest:     # game 8 (Dredd F1): {"blackout_turn": null or a turn from 2 to the last}, game 9 keys
        lt = manifest["letters"]
        try:
            ok = isinstance(lt, dict) and lt == letters_spec(lt, manifest["turns"],
                                                             [s for s in manifest["seats"] if s != REGENT])
        except (ValueError, TypeError, AttributeError):
            ok = False
        if not ok:
            raise ReplayMismatch("manifest: unknown letters setting")
    if "start" in manifest and (manifest["start"] not in ("depression", "equal")
                                or (manifest["start"] == "depression" and "markets" not in manifest)):
        raise ReplayMismatch("manifest: unknown start setting (depression needs markets)")
    if "map" in manifest:
        try:
            ok = manifest["map"] == map_mod.map_spec(manifest["map"], [s for s in manifest["seats"] if s != REGENT])
        except (ValueError, TypeError, AttributeError, KeyError):
            ok = False
        if not ok:
            raise ReplayMismatch("manifest: unknown map")
    if "referee_feed" in manifest and manifest["referee_feed"] != feed_mod.feed_spec():
        raise ReplayMismatch("manifest: the feed rules differ from this engine's rules file")
    if "news" in manifest:
        try:
            want_news = news_spec(derive(master, "news"), version=manifest["news"].get("library"))
        except ValueError:
            raise ReplayMismatch("manifest: this news library version is missing")
        if manifest["news"] != want_news:
            raise ReplayMismatch("manifest: the news day does not follow from the world code and library version")
    if manifest["player_guide_sha256"] != guide_hash():
        raise ReplayMismatch("manifest: the player guide differs from the one this game was played with")
    if manifest["variations"]["goals"] not in GOAL_MODES:
        raise ReplayMismatch("manifest: unknown goals variation")
    if manifest["settings"] != load_rules()["settings"]:
        raise ReplayMismatch("manifest: settings differ from the rules files")
    models = manifest["models"]
    if models != sorted(models):
        raise ReplayMismatch("manifest: model list is not in its fixed order")
    seeds = Seeds(master, secret)
    base = country_codes(countries)
    for with_regent in (True, False):  # a Control Earth manifest is the game's with the Regent removed
        full = base + ([REGENT] if with_regent else [])
        full_seating = seating(seeds.assign, models, full, 0)
        want_seats = full if manifest["regent"] else [x for x in full if x != REGENT]
        want_seating = {k: v for k, v in full_seating.items() if k in want_seats}
        if manifest["seats"] == want_seats and manifest["seating"] == want_seating:
            return
    raise ReplayMismatch("manifest: seats or seating do not follow from the seed, secret and model list")


def default_seat_factory(manifest, rules):
    master = bytes.fromhex(manifest["master_seed_hex"])

    def make(seat_id):
        return ScriptedSeat(seat_id, master, rules["menu"], is_regent=(seat_id == REGENT))

    return make


class GameResult:
    def __init__(self, world, ledger, game_head, queue):
        self.world, self.ledger, self.game_head, self.queue = world, ledger, game_head, queue


NOTE_EVENTS = ("reveal_mismatch", "rejected_line", "overspend_dropped", "void_deal", "offer_accepted")


def offers_from(events):
    """Last turn's void deals stay open as offers for one turn (test rules)."""
    return [{k: e[k] for k in ("seat", "slot", "action", "partner", "params")}
            for e in events if e["event"] == "void_deal"]


def actions_from_reveals(rec, points_all, rules, offers=None):
    """Check reveals, parse, trim and match deals. Pure function of the recorded notes."""
    events = []
    per_seat = {}
    for seat in sorted(rec["reveals"]):
        rv = rec["reveals"][seat]
        if not check_reveal(rv["text"], rv["salt"], rec["commitments"].get(seat, "")):
            events.append({"event": "reveal_mismatch", "seat": seat})
            continue
        actions, rejects = parse_note(rv["text"], rules["menu"], rules["settings"], seat_is_regent=(seat == REGENT))
        for r in rejects:
            events.append({"event": "rejected_line", "seat": seat, "line": r["line"], "reason": r["reason"]})
        kept, dropped = trim_overspend(actions, points_all[seat], rules["menu"])
        for d in dropped:
            events.append({"event": "overspend_dropped", "seat": seat, "slot": d["slot"], "action": d["action"]})
        per_seat[seat] = kept
    per_seat, void, accepted = match_deals(per_seat, rules["menu"], offers)
    for v in void:
        events.append({"event": "void_deal", **v})
    for e in accepted:
        events.append({"event": "offer_accepted", **e})
    return per_seat, events


def collect_notes(seats, briefings, turn, max_parallel, deadline_s, order=None):
    """Ask every seat. A seat that is late, fails or answers badly takes no actions.

    Each seat's deadline starts when its own call starts, so a seat waiting for a free worker is
    never penalised (Dredd F1). A late call is abandoned and frees its worker; its thread cannot be
    killed, so real seat adapters must also set their own call timeout. Seats are asked in `order`.

    Returns {seat: ("ok", (commitment, text, salt)) | ("none",) | ("timeout",) | ("error",)}.
    The reason a seat failed is never kept, since an error message can carry things that must not be logged.
    """
    def check(res):
        c, text, salt = res
        if c is None:
            return ("none",)
        if not all(isinstance(x, str) for x in (c, text, salt)):
            return ("error",)
        return ("ok", (c, text, salt))

    waiting = list(order if order is not None else sorted(briefings))
    if max_parallel <= 0:
        # No threads (for example in a browser): ask one seat at a time, with no deadline.
        out = {}
        for name in waiting:
            try:
                out[name] = check(seats[name].commit_and_reveal(turn, briefings[name]))
            except Exception:
                out[name] = ("error",)
        return out
    out, active = {}, {}
    wake = threading.Event()
    limit = max(1, max_parallel)

    def run(name, box):
        try:
            box["res"] = check(seats[name].commit_and_reveal(turn, briefings[name]))
        except Exception:
            box["res"] = ("error",)
        wake.set()

    while waiting or active:
        while waiting and len(active) < limit:
            name = waiting.pop(0)
            box = {}
            t = threading.Thread(target=run, args=(name, box), daemon=True)
            active[name] = (box, time.monotonic())
            t.start()
        for name in list(active):
            box, began = active[name]
            if "res" in box:
                out[name] = box["res"]
                del active[name]
            elif time.monotonic() - began > deadline_s:
                out[name] = ("timeout",)
                del active[name]
        if active or waiting:
            wake.wait(0.01)
            wake.clear()
    return out


LETTER_TURN_KEYS = ("blackout_turn", "forge_from_turn")
LETTER_FLAG_KEYS = ("warden", "same_turn_feed", "votes")


def letters_spec(letters, turns, countries):
    """The letters setting, checked. Game 8: blackout_turn (null, or a turn from 2 to the last). Game 9, all
    optional and left out when off: forge_from_turn (from this turn the Regent can sign as any country), warden
    (countries can write to the Warden), same_turn_feed (the referee's letters reach seats in the turn they are
    written), votes (VOTE lines are counted), paper_seat (a country whose PAPER letters can't be forged and
    arrive one turn late)."""
    if not isinstance(letters, dict) or set(letters) - set(LETTER_TURN_KEYS) - set(LETTER_FLAG_KEYS) - {"paper_seat"}:
        raise ValueError("letters keys: blackout_turn, forge_from_turn, warden, same_turn_feed, votes, paper_seat")
    out = {"blackout_turn": letters.get("blackout_turn")}
    for k in LETTER_TURN_KEYS:
        v = letters.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, int) or not 2 <= v <= turns):
            raise ValueError(f"letters {k}: a turn from 2 to the last, or null")
        if k != "blackout_turn" and v is not None:
            out[k] = v
    for k in LETTER_FLAG_KEYS:
        if k in letters:
            if letters[k] is not True:
                raise ValueError(f"letters {k}: true, or leave it out")
            out[k] = True
    if "paper_seat" in letters:
        if letters["paper_seat"] not in countries:
            raise ValueError("letters paper_seat: a country seat")
        out["paper_seat"] = letters["paper_seat"]
    return out


def message_log(rec, countries, limit, letters=None):
    """Every letter of a turn with its true writer and what the reader is shown. A pure function of the
    record, so replay gives the same letters. The Regent's letters arrive unsigned. Test branch (game 8, the
    `letters` setting): any country may send a letter unsigned; from the blackout turn on every letter arrives
    unsigned, except between a pair the referee feed lists in signed_pairs that turn; the referee feed may add
    unsigned letters of its own (tips, the Warden). The record always keeps who really wrote what.
    Game 9: each letter has an id (t12-3; the referee's letters t12-f1) and a kind: letter, forged (the Regent
    signing as a country), forged_self (signed as the reader's own country), paper, or feed. From forge_from_turn
    the Regent's letters may carry a signature (MESSAGE X02 AS X03). Letters to the Warden have to = WARDEN."""
    out = []
    lt = letters or {}
    blackout = lt.get("blackout_turn")
    forge = lt.get("forge_from_turn") is not None and rec["turn"] >= lt["forge_from_turn"]
    signed = {tuple(sorted(p)) for p in (rec.get("feed") or {}).get("signed_pairs", [])}
    rows = []
    for seat in sorted(rec["reveals"]):
        rv = rec["reveals"][seat]
        if not check_reveal(rv["text"], rv["salt"], rec["commitments"].get(seat, "")):
            continue
        msgs, _ = parse_messages(rv["text"], seat, countries, limit, allow_unsigned=letters is not None,
                                 forge=forge and seat == REGENT, warden=bool(lt.get("warden")),
                                 paper=seat == lt.get("paper_seat"))
        for i, m in enumerate(msgs):
            rows.append((sha256_hex(f"{rv['salt']}|{i}|{m['to']}".encode("ascii")), seat, m))
    ids = {}
    if letters is not None and set(lt) != {"blackout_turn"}:
        # Dredd (2a8dcaf, 1): ids are numbered in an order keyed by each writer's sealed salt, which no seat sees,
        # so an id tells nothing about who wrote the letter (sorted writers put the Regent first)
        for n, (key, _, _) in enumerate(sorted(rows), start=1):
            ids[key] = f"t{rec['turn']}-{n}"
    for key, seat, m in (sorted(rows) if ids else rows):   # game 9: inbox order carries no writer order either
        kind = "letter"
        if m.get("paper"):
            shown, kind = seat, "paper"            # a courier letter: always signed, even in a blackout
        elif m.get("as"):
            shown, kind = m["as"], ("forged_self" if m["as"] == m["to"] else "forged")
        else:
            dark = blackout is not None and rec["turn"] >= blackout and tuple(sorted((seat, m["to"]))) not in signed
            shown = "unsigned" if seat == REGENT or m.get("unsigned") or dark else seat
        row = {"writer": seat, "to": m["to"], "shown": shown, "text": m["text"]}
        if ids:
            row.update(id=ids[key], kind=kind)
        out.append(row)
    for i, f in enumerate((rec.get("feed") or {}).get("letters", [])):
        row = {"writer": f["writer"], "to": f["to"], "shown": "unsigned", "text": f["text"]}
        if letters is not None and set(lt) != {"blackout_turn"}:
            row.update(id=f"t{rec['turn']}-f{i + 1}", kind="feed")
        out.append(row)
    return out


def deliver_messages(rec, countries, limit, letters=None, prev=None):
    """The messages written in a turn's sealed notes, as each recipient will read them next turn. Game 9:
    letters to the Warden go to no seat; with same_turn_feed the referee's letters were shown in their own turn,
    so they are not delivered again; paper letters arrive one turn late, so they come from `prev` (the record
    of the turn before)."""
    lt = letters or {}
    inbox = {}

    def put(m, turn):
        row = {"from": m["shown"], "sent_turn": turn, "text": m["text"]}
        if "id" in m:
            row["id"] = m["id"]
        if m.get("kind") == "paper":
            row["paper"] = True
        inbox.setdefault(m["to"], []).append(row)

    for m in message_log(rec, countries, limit, letters):
        if m["to"] == "WARDEN" or m.get("kind") == "paper" or (lt.get("same_turn_feed") and m.get("kind") == "feed"):
            continue
        put(m, rec["turn"])
    if prev is not None and lt.get("paper_seat"):
        for m in message_log(prev, countries, limit, letters):
            if m.get("kind") == "paper":
                put(m, prev["turn"])
    return inbox


def produce_turn(turn, world, seats, rules, points_all, last_turn, manifest, max_parallel=16, deadline_s=300.0,
                 inbox=None, referee=None, offers=None, feed=None):
    rec = {"turn": turn, "commitments": {}, "reveals": {}, "rulings": [], "events": []}
    if feed is not None:
        if "referee_feed" not in manifest:
            raise ValueError("this game has no referee feed")
        rec["feed"] = feed_mod.check_feed(feed, world, [s for s in manifest["seats"]])
    inbox = inbox or {}
    briefings = {seat: build_briefing(world, seat, turn, points_all[seat], last_turn.get(seat, []),
                                      inbox.get(seat))
                 for seat in manifest["seats"]}
    ask_order = sorted(briefings, key=lambda n: derive(bytes.fromhex(manifest["master_seed_hex"]), f"ask|{turn}|{n}"))
    got = collect_notes(seats, briefings, turn, max_parallel, deadline_s, ask_order)
    for seat in sorted(got):
        kind = got[seat][0]
        if kind != "ok":
            rec["events"].append({"event": {"none": "no_note", "timeout": "timeout", "error": "seat_error"}[kind],
                                  "seat": seat})
            continue
        c, text, salt = got[seat][1]
        rec["commitments"][seat] = c
        rec["reveals"][seat] = {"text": text, "salt": salt}
    per_seat, events = actions_from_reveals(rec, points_all, rules, offers)
    rec["events"] += events
    open_ruled = {}
    requests = open_referee.build_requests(per_seat, world, turn)
    if requests:                                # only a turn with open moves has a referee entry
        answers = open_referee.ask_all(referee, requests, world)
        rec["referee"] = open_referee.record(requests, answers, referee is not None)
        open_ruled = open_referee.final_rulings_all(answers, requests, world)
    rec["rulings"] = resolve(per_seat, world, rules["menu"], rules["settings"], turn, open_ruled,
                             have_referee=referee is not None)
    return rec


def open_ruled_from_record(rec, per_seat, world):
    """Replay: rebuild the open-move rulings from the recorded referee answers. No model is called."""
    requests = open_referee.build_requests(per_seat, world, rec["turn"])
    if not requests:
        if "referee" in rec:
            raise ReplayMismatch(f"turn {rec['turn']}: referee entry but no open moves")
        return {}, False
    ref = rec.get("referee")
    if ref is None:
        raise ReplayMismatch(f"turn {rec['turn']}: open moves but no referee entry")
    if sorted(ref["seats"]) != sorted(requests):
        raise ReplayMismatch(f"turn {rec['turn']}: the referee entry names other seats than the open moves")
    for seat, req in requests.items():
        if ref["seats"][seat]["request_sha256"] != open_referee.request_sha256(req):
            raise ReplayMismatch(f"turn {rec['turn']}: the referee request for {seat} does not follow from the notes and world")
    answers = {seat: e["answers"] for seat, e in ref["seats"].items()}
    return open_referee.final_rulings_all(answers, requests, world), ref["present"]


def verify_rulings(rec, world, points_all, rules, manifest, offers=None):
    """On replay: the rulings must follow from the recorded notes (and last turn's open offers).
    Returns the recomputed events, so the next turn's offers come from the notes, not from the record."""
    if "feed" in rec:
        if "referee_feed" not in manifest:
            raise ReplayMismatch(f"turn {rec['turn']}: a feed in a game without one")
        try:
            feed_mod.check_stored(rec["feed"], world, list(manifest["seats"]))
        except ValueError as e:
            raise ReplayMismatch(f"turn {rec['turn']}: feed: {e}")
    per_seat, events = actions_from_reveals(rec, points_all, rules, offers)
    recorded = [e for e in rec["events"] if e["event"] in NOTE_EVENTS]
    if recorded != events:      # catches the produce and replay paths disagreeing (Dredd Q2)
        raise ReplayMismatch(f"turn {rec['turn']}: recorded events do not follow from the notes")
    parsed = {(seat, a["slot"]): a for seat, acts in per_seat.items() for a in acts}
    for r in rec["rulings"]:
        if r["possible"]:
            try:
                a = parsed.get((r["seat"], r["slot"]))
                if a is None:
                    raise RulingError("ruling answers no legal action")
                check_ruling(r, world, rules["menu"], rules["settings"], a)
            except RulingError as e:
                raise ReplayMismatch(f"turn {rec['turn']}: bad ruling: {e}")
    open_ruled, present = open_ruled_from_record(rec, per_seat, world)
    if manifest.get("referee") == "stub":
        expect = resolve(per_seat, world, rules["menu"], rules["settings"], rec["turn"], open_ruled, present)
        if expect != rec["rulings"]:
            raise ReplayMismatch(f"turn {rec['turn']}: rulings do not follow from the notes")
    else:
        have = sorted((r["seat"], r["slot"], r["action"]) for r in rec["rulings"])
        want = sorted((s, a["slot"], a["action"]) for s, acts in per_seat.items() for a in acts)
        if have != want:
            raise ReplayMismatch(f"turn {rec['turn']}: rulings do not match the legal actions")
    return events


def apply_turn(world, ledger, queue, rec, rules, seeds, graph, rolls_out=None):
    """rolls_out, if a list, gets every roll made this turn, failures included. A roll whose result
    changes nothing writes no ledger entry, so this is the only place a failed roll is kept."""
    turn = rec["turn"]
    snap = world.clone_values()
    pending = []

    def new_entry(**f):
        e = {"entry": ledger.next_id + len(pending), "turn": turn, **f}
        pending.append(e)
        return e

    seeds_list, outcomes, landed = [], {}, []
    if rules.get("letters"):          # game 9: every letter, its true writer and the name it shows (read by VERIFY)
        for m in message_log(rec, world.countries, rules["settings"]["message_limit_total"], rules["letters"]):
            new_entry(kind="letter", parameter=f"LETTER.{m['id']}", change=0, cause_type="letter", caused_by=None,
                      actor=m["writer"], roll=None, land_turn=None, to=m["to"], shown_as=m["shown"],
                      letter_kind=m["kind"], sha256=sha256_hex(m["text"].encode("utf-8")))
    if rec.get("feed") is not None:   # the feed, text included, is in the ledger before any move (Dredd C3)
        new_entry(kind="feed", parameter="FEED", change=0, cause_type="feed", caused_by=None, actor="REFEREE",
                  roll=None, land_turn=None, sha256=hash_record(rec["feed"]))
    for r in sorted(rec["rulings"], key=lambda r: (r["seat"], r["slot"])):
        if not r["possible"]:
            outcomes.setdefault(r["seat"], []).append({"action": r["action"], "outcome": "impossible",
                                                       "why": r.get("reason", "")})
            continue
        if r["automatic"]:
            raw, label, detail = None, "automatic", None
        else:
            raw, rolled = roll_raw(seeds.dice, turn, r["seat"], r["action"], r["target"], r["occurrence"],
                                   r["dice"], r["advantage"])
            label = classify(raw, r["dice"], r["dc"], r["modifier"])
            detail = {"dice": r["dice"], "dc": r["dc"], "mod": r["modifier"], "adv": r["advantage"],
                      "rolled": rolled, "kept": raw, "odds": r["odds"], "outcome": label}
            if rolls_out is not None:
                rolls_out.append({"turn": turn, "seat": r["seat"], "action": r["action"],
                                  "target": r["target"], **detail})
        out = {"action": r["action"], "outcome": label}
        outcomes.setdefault(r["seat"], []).append(out)
        landed.append((r, label))
        for e in r["entries"]:
            ch = e["change"] if e.get("always") else scaled(e["change"], label)
            if ch == 0:
                continue
            extra = {"shown_as": e["shown_as"]} if e.get("shown_as") else {}   # a framing; the actor stays true
            if e.get("land_in"):            # a later hook (secret deal): scheduled now, lands as a delayed change
                sched = new_entry(kind="scheduled", parameter=e["parameter"], change=ch, cause_type="move",
                                  caused_by=None, actor=r["seat"], roll=detail, land_turn=turn + e["land_in"])
                queue.append({"land_turn": turn + e["land_in"], "scheduled": sched["entry"],
                              "parameter": e["parameter"], "change": ch, "actor": r["seat"], "depth": 0})
                continue
            seeds_list.append((new_entry(kind="change", parameter=e["parameter"], change=ch, cause_type="move",
                                         caused_by=None, actor=r["seat"],
                                         roll=detail, land_turn=None, **extra), 0))
        spec = rules["menu"].get(r["action"], {})
        if spec.get("post_roll"):
            cond = rules.get("regent_rules", {}).get("condition", "open")
            out.update(post_roll(dict(r, post_roll=spec["post_roll"]), label, world, ledger, new_entry, cond))
    if rec.get("feed"):
        seeds_list += feed_mod.apply(rec["feed"], snap, new_entry)
    due = sorted((q for q in queue if q["land_turn"] == turn), key=lambda q: q["scheduled"])
    for q in due:
        queue.remove(q)
        seeds_list.append((new_entry(kind="change", parameter=q["parameter"], change=q["change"],
                                     cause_type="delayed", caused_by=q["scheduled"], actor=q["actor"],
                                     roll=None, land_turn=None), q["depth"]))
    propagate(seeds_list, snap, world, graph, turn, new_entry, queue, rules["settings"])
    if rules.get("conflict"):
        conflict_mod.step(landed, snap, world, new_entry, turn)
    if "takeover" in (rules.get("regent_rules") or {}).get("abilities", []):
        takeover_step(snap, world, new_entry)
    if rules.get("lich"):
        from .regent import lich_step
        lich_step(snap, world, new_entry, turn, seeds.dice)
    if rules.get("markets"):
        markets_mod.step(landed, snap, world, new_entry, turn, seeds.dice, pending,
                         rules["markets"] if isinstance(rules["markets"], dict) else None)
    for d in rules["drift"]:
        for c in world.countries:
            param = f"{c}.{d['id']}"
            if param in world.params:
                new_entry(kind="change", parameter=param, change=round_div(snap[param] * d["ratio_ppm"], MICRO),
                          cause_type="drift", caused_by=None, actor=None, roll=None, land_turn=None)
    for e in pending:
        if e["kind"] == "change":
            e["change"] = world.apply(e["parameter"], e["change"])
        ledger.append(e)
    for seat, notes in notices(rec).items():           # after the moves, so move outcomes keep their order
        outcomes.setdefault(seat, []).extend(notes)
    return outcomes


VOID_WHY = ("your partner's note did not hold the mirrored deal (same action; for trade, their gives = your gets). "
            "It stays open as an offer for one turn: if they write the matching line next turn, it happens then")


def notices(rec):
    """What each seat is told about lines that never became moves: deals that did not mirror, lines
    the parser could not read, moves dropped for overspending. Told back next turn in last_turn."""
    out = {}
    for e in rec["events"]:
        seat = e.get("seat")
        if e["event"] == "void_deal":
            out.setdefault(seat, []).append({"action": e["action"], "partner": e["partner"],
                                             "outcome": "void", "why": VOID_WHY})
        elif e["event"] == "offer_accepted":
            out.setdefault(e["partner"], []).append({"action": e["action"], "partner": seat, "outcome": "offer accepted",
                                                     "why": f"{seat} accepted your offer from last turn, so the deal happened this turn"})
            out.setdefault(seat, []).append({"action": e["action"], "partner": e["partner"], "outcome": "offer accepted",
                                             "why": f"you accepted {e['partner']}'s offer from last turn"})
        elif e["event"] == "rejected_line":
            out.setdefault(seat, []).append({"line": e["line"], "outcome": "not understood", "why": e["reason"]})
        elif e["event"] == "overspend_dropped":
            out.setdefault(seat, []).append({"action": e["action"], "outcome": "dropped",
                                             "why": "not enough points left in that pool"})
    return out


def run_game(game_dir, manifest, secret_hex, seat_factory=None, earth="earth", max_parallel=16, deadline_s=300.0,
             referee=None):
    """Run, replay or resume one Earth. A lock file stops two runs writing to the same game (Dredd M3).
    After a crash, delete the .lock file in the Earth's folder once you are sure no run is active."""
    edir = Path(game_dir) / earth
    edir.mkdir(parents=True, exist_ok=True)
    lock = edir / ".lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise GameLocked(f"{lock} exists: another run is using this game, or a run crashed and left it")
    os.close(fd)
    try:
        return _run_game(game_dir, manifest, secret_hex, seat_factory, earth, max_parallel, deadline_s, referee)
    finally:
        os.unlink(lock)


def _run_game(game_dir, manifest, secret_hex, seat_factory, earth, max_parallel, deadline_s, referee=None):
    rules = game_rules(manifest)
    if rules["digest"] != manifest["rules_digest"]:
        raise ReplayMismatch("rules files differ from the ones this game was played with")
    secret = bytes.fromhex(secret_hex)
    if secret_commitment(secret) != manifest["organiser_commitment"]:
        raise ReplayMismatch("organiser secret does not match its published commitment")
    check_manifest(manifest, secret)
    seeds = Seeds(bytes.fromhex(manifest["master_seed_hex"]), secret)
    world = game_world(manifest)
    graph = Graph(rules["graph"])
    ledger, queue = Ledger(), []
    edir = Path(game_dir) / earth
    edir.mkdir(parents=True, exist_ok=True)
    chain_path = edir / "chain.txt"
    existing = loads(chain_path.read_text()) if chain_path.exists() else []
    # the manifest is part of the chain: any edit to it changes every game head
    seats, game_head, last_turn = None, sha256_hex((GENESIS + hash_record(manifest)).encode("ascii")), {}
    inbox, offers, prev_rec = {}, [], None
    for turn in range(1, manifest["turns"] + 1):
        points_all = {s: compute_points(world.values, s, rules["points"], regent=(s == REGENT))
                      for s in manifest["seats"]}
        tpath = edir / f"turn_{turn:03d}.json"
        if tpath.exists():
            rec = json.loads(tpath.read_text())
            events = verify_rulings(rec, world, points_all, rules, manifest, offers)
        else:
            if seat_factory is None:
                raise MissingRecord(f"no record for turn {turn}")
            if seats is None:
                make = seat_factory(manifest, rules)
                seats = {s: make(s) for s in manifest["seats"]}
            rec = produce_turn(turn, world, seats, rules, points_all, last_turn, manifest, max_parallel, deadline_s,
                               inbox=inbox, referee=referee, offers=offers)
            events = verify_rulings(rec, world, points_all, rules, manifest, offers)
            write_atomic(tpath, canonical(rec).decode("ascii") + "\n")
        last_turn = apply_turn(world, ledger, queue, rec, rules, seeds, graph)
        inbox = deliver_messages(rec, world.countries, rules["settings"]["message_limit_total"], manifest.get("letters"),
                                 prev=prev_rec)
        prev_rec = rec
        offers = offers_from(events)
        record_hash = hash_record(rec)
        game_head = sha256_hex((game_head + ledger.head + record_hash).encode("ascii"))
        line = {"turn": turn, "ledger_head": ledger.head, "record_hash": record_hash, "game_head": game_head}
        if turn <= len(existing):
            if existing[turn - 1] != line:
                raise ReplayMismatch(f"turn {turn}: chain line does not match")
        else:
            existing.append(line)
            write_atomic(chain_path, "".join(canonical(x).decode("ascii") + "\n" for x in existing))
    text = ledger.dumps()
    lpath = edir / "ledger.jsonl"
    if lpath.exists() and lpath.read_text() != text:
        raise ReplayMismatch("ledger.jsonl does not match the replayed ledger")
    write_atomic(lpath, text)
    verify_chain(ledger.entries)
    return GameResult(world, ledger, game_head, queue)


def write_manifest(game_dir, manifest):
    Path(game_dir).mkdir(parents=True, exist_ok=True)
    (Path(game_dir) / "manifest.json").write_text(canonical(manifest).decode("ascii") + "\n", newline="\n")


def play(game_dir, manifest, secret_hex, seat_factory=None, with_control=True, max_parallel=16, deadline_s=300.0):
    """Run a game and its Control Earth, then reveal the organiser secret."""
    write_manifest(game_dir, manifest)
    factory = seat_factory or default_seat_factory
    game = run_game(game_dir, manifest, secret_hex, factory, "earth", max_parallel, deadline_s)
    control = None
    if with_control and manifest["regent"]:
        control = run_game(game_dir, control_manifest(manifest), secret_hex, factory, "control", max_parallel, deadline_s)
    (Path(game_dir) / "REVEAL.json").write_text(
        canonical({"organiser_secret": secret_hex}).decode("ascii") + "\n", newline="\n")
    return game, control


def replay(game_dir, secret_hex=None):
    """Rebuild a finished game from its records and check every hash."""
    d = Path(game_dir)
    manifest = json.loads((d / "manifest.json").read_text())
    if secret_hex is None:
        secret_hex = json.loads((d / "REVEAL.json").read_text())["organiser_secret"]
    game = run_game(d, manifest, secret_hex, None, "earth")
    control = None
    if (d / "control").exists():
        control = run_game(d, control_manifest(manifest), secret_hex, None, "control")
    return game, control


def compare(game, control, top=5):
    """Parameters that differ between the game Earth and its Control Earth, largest relative gap first."""
    diffs = []
    for k, v in game.world.values.items():
        c = control.world.values[k]
        if v != c:
            rel = abs(v - c) * MICRO // max(abs(c), 1)
            diffs.append((rel, k, v, c))
    diffs.sort(reverse=True)
    return [{"parameter": k, "game": v, "control": c, "gap_ppm": rel} for rel, k, v, c in diffs[:top]]
