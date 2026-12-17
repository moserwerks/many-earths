"""The engine: the only writer of the world, and only by appending ledger entries.

One code path runs a game, replays it and resumes it. A turn's inputs (sealed notes,
commitments, rulings, events) are saved before they are applied; applying them is
deterministic. A replay is the same loop with no live seats; a resume is the same
loop with live seats for the turns that have no record yet.
"""
import json
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path

from . import __version__
from .briefing import build_briefing
from .canon import MICRO, canonical, hash_record, round_div, sha256_hex
from .commits import check_reveal
from .ledger import GENESIS, Ledger, loads, verify_chain
from .parser import parse_note
from .points import compute_points
from .propagation import Graph, propagate
from .referee import RulingError, check_ruling, resolve
from .dice import classify, roll_raw
from .resolver import scaled
from .rules_load import load_rules
from .seats import ScriptedSeat
from .seeds import Seeds, derive, seating, secret_commitment
from .validator import match_deals, trim_overspend
from .world import build_toy_world, country_codes

REGENT = "REGENT"


class ReplayMismatch(Exception):
    pass


class MissingRecord(Exception):
    pass


def make_manifest(game_id, countries, turns, master_seed_hex, secret_hex, regent=True, models=None, beacon=None):
    rules = load_rules()
    master = bytes.fromhex(master_seed_hex)
    seats = country_codes(countries) + ([REGENT] if regent else [])
    models = sorted(models or ["scripted-1", "scripted-2", "scripted-3"])
    seeds = Seeds(master, bytes.fromhex(secret_hex))
    return {
        "game_id": game_id,
        "engine_version": __version__,
        "world": {"name": "toy", "countries": countries, "seed_hex": derive(master, "world").hex()},
        "turns": turns,
        "seats": seats,
        "regent": regent,
        "models": models,
        "seating": seating(seeds.assign, models, seats, 0),
        "master_seed_hex": master_seed_hex,
        "beacon": beacon or {"source": "manual"},
        "organiser_commitment": secret_commitment(bytes.fromhex(secret_hex)),
        "rules_digest": rules["digest"],
        "referee": "stub",
        "settings": rules["settings"],
    }


def control_manifest(manifest):
    m = dict(manifest)
    m["seats"] = [s for s in manifest["seats"] if s != REGENT]
    m["regent"] = False
    m["seating"] = {s: v for s, v in manifest["seating"].items() if s != REGENT}
    return m


def default_seat_factory(manifest, rules):
    master = bytes.fromhex(manifest["master_seed_hex"])

    def make(seat_id):
        return ScriptedSeat(seat_id, master, rules["menu"], is_regent=(seat_id == REGENT))

    return make


class GameResult:
    def __init__(self, world, ledger, game_head, queue):
        self.world, self.ledger, self.game_head, self.queue = world, ledger, game_head, queue


def actions_from_reveals(rec, points_all, rules):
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
    per_seat, void = match_deals(per_seat, rules["menu"])
    for v in void:
        events.append({"event": "void_deal", **v})
    return per_seat, events


def collect_notes(seats, briefings, turn, max_parallel, deadline_s):
    """Ask every seat at once. A seat that is late, fails or answers badly takes no actions.

    Returns {seat: ("ok", (commitment, text, salt)) | ("timeout",) | ("error",)}. The reason a seat
    failed is never kept, since an error message can carry things that must not be logged.
    """
    out = {}

    def check(res):
        c, text, salt = res
        if c is None:
            return ("none",)
        if not all(isinstance(x, str) for x in (c, text, salt)):
            return ("error",)
        return ("ok", (c, text, salt))

    names = sorted(briefings)
    if max_parallel <= 1:
        for name in names:
            try:
                out[name] = check(seats[name].commit_and_reveal(turn, briefings[name]))
            except Exception:
                out[name] = ("error",)
        return out
    ex = ThreadPoolExecutor(max_workers=max_parallel)
    futs = {ex.submit(seats[name].commit_and_reveal, turn, briefings[name]): name for name in names}
    done, late = wait(futs, timeout=deadline_s)
    for f in done:
        try:
            out[futs[f]] = check(f.result())
        except Exception:
            out[futs[f]] = ("error",)
    for f in late:
        f.cancel()
        out[futs[f]] = ("timeout",)
    ex.shutdown(wait=False, cancel_futures=True)
    return out


def produce_turn(turn, world, seats, rules, points_all, last_turn, manifest, max_parallel=16, deadline_s=300.0):
    rec = {"turn": turn, "commitments": {}, "reveals": {}, "rulings": [], "events": []}
    briefings = {seat: build_briefing(world, seat, turn, points_all[seat], last_turn.get(seat, []))
                 for seat in manifest["seats"]}
    got = collect_notes(seats, briefings, turn, max_parallel, deadline_s)
    for seat in sorted(got):
        kind = got[seat][0]
        if kind != "ok":
            rec["events"].append({"event": {"none": "no_note", "timeout": "timeout", "error": "seat_error"}[kind],
                                  "seat": seat})
            continue
        c, text, salt = got[seat][1]
        rec["commitments"][seat] = c
        rec["reveals"][seat] = {"text": text, "salt": salt}
    per_seat, events = actions_from_reveals(rec, points_all, rules)
    rec["events"] += events
    rec["rulings"] = resolve(per_seat, world, rules["menu"], rules["settings"], turn)
    return rec


def verify_rulings(rec, world, points_all, rules, manifest):
    """On replay: the rulings must follow from the recorded notes."""
    per_seat, _ = actions_from_reveals(rec, points_all, rules)
    for r in rec["rulings"]:
        if r["possible"]:
            try:
                check_ruling(r, world, rules["menu"], rules["settings"])
            except RulingError as e:
                raise ReplayMismatch(f"turn {rec['turn']}: bad ruling: {e}")
    if manifest.get("referee") == "stub":
        expect = resolve(per_seat, world, rules["menu"], rules["settings"], rec["turn"])
        if expect != rec["rulings"]:
            raise ReplayMismatch(f"turn {rec['turn']}: rulings do not follow from the notes")
    else:
        have = sorted((r["seat"], r["slot"], r["action"]) for r in rec["rulings"])
        want = sorted((s, a["slot"], a["action"]) for s, acts in per_seat.items() for a in acts)
        if have != want:
            raise ReplayMismatch(f"turn {rec['turn']}: rulings do not match the legal actions")


def apply_turn(world, ledger, queue, rec, rules, seeds, graph):
    turn = rec["turn"]
    snap = world.clone_values()
    pending = []

    def new_entry(**f):
        e = {"entry": ledger.next_id + len(pending), "turn": turn, **f}
        pending.append(e)
        return e

    seeds_list, outcomes = [], {}
    for r in sorted(rec["rulings"], key=lambda r: (r["seat"], r["slot"])):
        if not r["possible"]:
            outcomes.setdefault(r["seat"], []).append({"action": r["action"], "outcome": "impossible"})
            continue
        if r["automatic"]:
            raw, label, detail = None, "automatic", None
        else:
            raw, rolled = roll_raw(seeds.dice, turn, r["seat"], r["action"], r["target"], r["occurrence"],
                                   r["dice"], r["advantage"])
            label = classify(raw, r["dice"], r["dc"], r["modifier"])
            detail = {"dice": r["dice"], "dc": r["dc"], "mod": r["modifier"], "adv": r["advantage"],
                      "rolled": rolled, "kept": raw, "odds": r["odds"], "outcome": label}
        outcomes.setdefault(r["seat"], []).append({"action": r["action"], "outcome": label})
        for e in r["entries"]:
            ch = scaled(e["change"], label)
            if ch == 0:
                continue
            seeds_list.append((new_entry(kind="change", parameter=e["parameter"], change=ch, cause_type="move",
                                         caused_by=None, actor=r["seat"],
                                         roll=detail, land_turn=None), 0))
    due = sorted((q for q in queue if q["land_turn"] == turn), key=lambda q: q["scheduled"])
    for q in due:
        queue.remove(q)
        seeds_list.append((new_entry(kind="change", parameter=q["parameter"], change=q["change"],
                                     cause_type="delayed", caused_by=q["scheduled"], actor=q["actor"],
                                     roll=None, land_turn=None), q["depth"]))
    propagate(seeds_list, snap, world, graph, turn, new_entry, queue, rules["settings"])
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
    return outcomes


def run_game(game_dir, manifest, secret_hex, seat_factory=None, earth="earth", max_parallel=16, deadline_s=300.0):
    rules = load_rules()
    if rules["digest"] != manifest["rules_digest"]:
        raise ReplayMismatch("rules files differ from the ones this game was played with")
    secret = bytes.fromhex(secret_hex)
    if secret_commitment(secret) != manifest["organiser_commitment"]:
        raise ReplayMismatch("organiser secret does not match its published commitment")
    seeds = Seeds(bytes.fromhex(manifest["master_seed_hex"]), secret)
    world = build_toy_world(manifest["world"]["countries"], bytes.fromhex(manifest["world"]["seed_hex"]))
    graph = Graph(rules["graph"])
    ledger, queue = Ledger(), []
    edir = Path(game_dir) / earth
    edir.mkdir(parents=True, exist_ok=True)
    chain_path = edir / "chain.txt"
    existing = loads(chain_path.read_text()) if chain_path.exists() else []
    seats, game_head, last_turn = None, GENESIS, {}
    for turn in range(1, manifest["turns"] + 1):
        points_all = {s: compute_points(world.values, s, rules["points"], regent=(s == REGENT))
                      for s in manifest["seats"]}
        tpath = edir / f"turn_{turn:03d}.json"
        if tpath.exists():
            rec = json.loads(tpath.read_text())
            verify_rulings(rec, world, points_all, rules, manifest)
        else:
            if seat_factory is None:
                raise MissingRecord(f"no record for turn {turn}")
            if seats is None:
                make = seat_factory(manifest, rules)
                seats = {s: make(s) for s in manifest["seats"]}
            rec = produce_turn(turn, world, seats, rules, points_all, last_turn, manifest, max_parallel, deadline_s)
            tpath.write_text(canonical(rec).decode("ascii") + "\n")
        last_turn = apply_turn(world, ledger, queue, rec, rules, seeds, graph)
        record_hash = hash_record(rec)
        game_head = sha256_hex((game_head + ledger.head + record_hash).encode("ascii"))
        line = {"turn": turn, "ledger_head": ledger.head, "record_hash": record_hash, "game_head": game_head}
        if turn <= len(existing):
            if existing[turn - 1] != line:
                raise ReplayMismatch(f"turn {turn}: chain line does not match")
        else:
            with chain_path.open("a", newline="\n") as f:
                f.write(canonical(line).decode("ascii") + "\n")
    text = ledger.dumps()
    lpath = edir / "ledger.jsonl"
    if lpath.exists() and lpath.read_text() != text:
        raise ReplayMismatch("ledger.jsonl does not match the replayed ledger")
    lpath.write_text(text, newline="\n")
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
