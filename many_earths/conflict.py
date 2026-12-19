"""A minimal conflict record (test branch; Dredd plan item 3). Off by default.

One record per pair of countries, kept as three public world parameters owned by CONFLICT, so it is in the
ledger and replays exactly:
  CONFLICT.<A>_<B>_status     0 none, 1 dispute, 2 active war, 3 ceasefire, 4 settled
  CONFLICT.<A>_<B>_intensity  0 to 5
  CONFLICT.<A>_<B>_started    the turn the current war started (0: before the game, or never)
A landed military operation makes it an active war and raises intensity (1, or 2 on a strong roll); landed
sanctions or a blockade make a dispute out of nothing. A ceasefire both sides list sets intensity to 0; a
treaty between the parties during a ceasefire, or during a dispute that never became a war, settles it.
Each turn of active war drifts both parties' population and GDP down and military spending up, scaled by
intensity (from the start-of-turn numbers).
The manifest's `conflict` entry holds the rules file's sha256 and the one conflict a game may start with.
No contested areas yet.
"""
import hashlib
import json
from pathlib import Path

from .canon import MICRO, round_div

FILE = Path(__file__).parent / "rules" / "conflict_rules.json"
OWNER = "CONFLICT"


def _raw():
    return FILE.read_bytes()


def rules_file():
    return json.loads(_raw().decode("utf-8"))


STATUSES = tuple(rules_file()["statuses"])


def pair(a, b):
    return "_".join(sorted((a, b)))


def pid(a, b, field):
    return f"{OWNER}.{pair(a, b)}_{field}"


def conflict_spec(start=None, seats=()):
    """The manifest entry. start is None or {"parties": [A, B], "status": dispute|active_war|ceasefire,
    "intensity": 0..5}. Raises ValueError on anything else."""
    out = {"rules_sha256": hashlib.sha256(_raw()).hexdigest(), "start": None}
    if start:
        parties = sorted(start.get("parties", []))
        status, inten = start.get("status"), start.get("intensity", 0)
        if (len(parties) != 2 or parties[0] == parties[1] or any(p not in seats or p == "REGENT" for p in parties)
                or status not in ("dispute", "active_war", "ceasefire") or not isinstance(inten, int)
                or isinstance(inten, bool) or not 0 <= inten <= rules_file()["max_intensity"]
                or (status == "active_war") != (inten > 0)):
            raise ValueError("a starting conflict needs two countries, a status and a matching intensity")
        out["start"] = {"parties": parties, "status": status, "intensity": inten}
    return out


def add_params(world, spec):
    if not spec:
        return world
    top = rules_file()["max_intensity"]
    cs = world.countries
    for i, a in enumerate(cs):
        for b in cs[i + 1:]:
            for field, hi, unit in (("status", len(STATUSES) - 1, "status code"), ("intensity", top, "0 to 5"),
                                    ("started", 10 ** 6, "turn")):
                k = pid(a, b, field)
                world.params[k] = {"owner": OWNER, "id": k.split(".", 1)[1], "group": "conflict", "unit": unit,
                                   "baseline": 0, "min": 0, "max": hi * MICRO, "visibility": "public",
                                   "source": "generated"}
                world.values[k] = 0
    for c in cs:                                   # forces held back for a strike, private (massing)
        k = f"{c}.military_reserve"
        world.params[k] = {"owner": c, "id": "military_reserve", "group": "conflict", "unit": "reserve points",
                           "baseline": 0, "min": 0, "max": rules_file()["reserve_max"] * MICRO,
                           "visibility": "private", "source": "generated"}
        world.values[k] = 0
    st = spec.get("start")
    if st:
        a, b = st["parties"]
        for field, v in (("status", STATUSES.index(st["status"])), ("intensity", st["intensity"])):
            world.values[pid(a, b, field)] = v * MICRO
            world.params[pid(a, b, field)]["baseline"] = v * MICRO
    return world


def step(rulings_with_labels, snap, world, new_entry, turn):
    """Write this turn's conflict entries. rulings_with_labels: [(ruling, label)] in ruling order.
    Status changes carry the move's seat as actor; war drift has no actor."""
    f = rules_file()
    top = f["max_intensity"]
    state = {}

    def get(a, b, field):
        return state.get((pair(a, b), field), snap.get(pid(a, b, field), 0) // MICRO)

    def put(a, b, field, v, actor):
        state[(pair(a, b), field)] = v
        state.setdefault(("actor", pair(a, b), field), actor)

    landed = ("success", "strong", "automatic")
    for r, label in rulings_with_labels:
        if not r["possible"] or label not in landed:
            continue
        a, b = r["seat"], r["target"]
        if pid(a, b, "status") not in world.params:
            continue
        status = STATUSES[get(a, b, "status")]
        if r["action"] in f["raise"] and label in f["raise"][r["action"]]:
            if status != "active_war":
                put(a, b, "status", STATUSES.index("active_war"), a)
                put(a, b, "started", turn, a)
            put(a, b, "intensity", min(top, get(a, b, "intensity") + f["raise"][r["action"]][label]), a)
        elif r["action"] in f["dispute_from"] and status == "none":
            put(a, b, "status", STATUSES.index("dispute"), a)
        elif r["action"] == f["ceasefire"] and status == "active_war":
            put(a, b, "status", STATUSES.index("ceasefire"), a)
            put(a, b, "intensity", 0, a)
        elif r["action"] == f["settle"] and status in f["settle_from"]:   # game 7 replay note: a dispute settles too
            put(a, b, "status", STATUSES.index("settled"), a)
    for key, v in sorted((k, v) for k, v in state.items() if k[0] != "actor"):
        p = f"{OWNER}.{key[0]}_{key[1]}"
        ch = v * MICRO - snap[p]
        if ch:
            new_entry(kind="change", parameter=p, change=ch, cause_type="conflict", caused_by=None,
                      actor=state[("actor",) + key], roll=None, land_turn=None)
    cs = world.countries
    for i, a in enumerate(cs):                    # drift from the start-of-turn record
        for b in cs[i + 1:]:
            if pid(a, b, "status") not in snap or STATUSES[snap[pid(a, b, "status")] // MICRO] != "active_war":
                continue
            inten = snap[pid(a, b, "intensity")] // MICRO
            for c in (a, b):
                for k, ppm in sorted(f["war_drift_per_intensity_ppm"].items()):
                    p = f"{c}.{k}"
                    if p in world.params and inten:
                        new_entry(kind="change", parameter=p, change=round_div(snap[p] * ppm * inten, MICRO),
                                  cause_type="war", caused_by=None, actor=None, roll=None, land_turn=None)


def records(world):
    """Every pair whose status is not none, for briefings and the end screen."""
    out = []
    cs = world.countries
    for i, a in enumerate(cs):
        for b in cs[i + 1:]:
            k = pid(a, b, "status")
            if k in world.values and world.values[k]:
                out.append({"parties": [a, b], "status": STATUSES[world.values[k] // MICRO],
                            "intensity": world.values[pid(a, b, "intensity")] // MICRO,
                            "started_turn": world.values[pid(a, b, "started")] // MICRO})
    return out
