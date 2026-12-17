"""A game played one turn at a time, with one human seat. It runs in a browser (Pyodide) or anywhere.

It is not a second engine: each turn calls the same produce_turn and apply_turn the engine uses, and
the other seats are the scripted seats. A Control Earth (no Regent) runs alongside, so the end of the
game can say what the Regent changed. Nothing here calls the network.
"""
import json

from .briefing import build_briefing
from .canon import MICRO, canonical, hash_record, sha256_hex
from .commits import commit
from .dice import roll_raw
from .engine import REGENT, apply_turn, check_manifest, control_manifest, make_manifest, produce_turn
from .ledger import GENESIS, Ledger
from .parser import parse_note
from .points import compute_points
from .propagation import Graph
from .rules_load import load_rules
from .seats import ScriptedSeat
from .seeds import Seeds, derive
from .validator import trim_overspend
from .world import build_toy_world

SHOWN = ("gdp", "population", "workforce", "military_spending", "partners", "unrest")


class _HumanSeat:
    def __init__(self, seed):
        self.seed, self.pending = seed, ""

    def commit_and_reveal(self, turn, briefing):
        salt = derive(self.seed, f"salt|{turn}")
        return commit(self.pending, salt), self.pending, salt.hex()


class _Earth:
    def __init__(self, manifest, rules, secret, human):
        check_manifest(manifest, secret)
        self.manifest, self.rules, self.human = manifest, rules, human
        master = bytes.fromhex(manifest["master_seed_hex"])
        self.seeds = Seeds(master, secret)
        self.world = build_toy_world(manifest["world"]["countries"], bytes.fromhex(manifest["world"]["seed_hex"]))
        self.start = dict(self.world.values)
        self.graph = Graph(rules["graph"])
        self.ledger, self.queue, self.records = Ledger(), [], []
        self.last_turn = {}
        self.head = sha256_hex((GENESIS + hash_record(manifest)).encode("ascii"))
        self.seats = {s: ScriptedSeat(s, master, rules["menu"], is_regent=(s == REGENT)) for s in manifest["seats"]}
        self.human_seat = None
        if human in self.seats:
            self.human_seat = _HumanSeat(derive(master, f"human|{human}"))
            self.seats[human] = self.human_seat

    def points(self):
        return {s: compute_points(self.world.values, s, self.rules["points"], regent=(s == REGENT))
                for s in self.manifest["seats"]}

    def step(self, turn, note):
        if self.human_seat is not None:
            self.human_seat.pending = note
        pts = self.points()
        rec = produce_turn(turn, self.world, self.seats, self.rules, pts, self.last_turn, self.manifest, 0)
        self.last_turn = apply_turn(self.world, self.ledger, self.queue, rec, self.rules, self.seeds, self.graph)
        self.head = sha256_hex((self.head + self.ledger.head + hash_record(rec)).encode("ascii"))
        self.records.append(rec)
        return rec


class Session:
    def __init__(self, countries=5, seat="X01", turns=8, master_hex=None, secret_hex=None, game_id="web"):
        import os
        master_hex = master_hex or os.urandom(32).hex()
        self.secret_hex = secret_hex or os.urandom(32).hex()
        self.rules = load_rules()
        self.manifest = make_manifest(game_id, countries, turns, master_hex, self.secret_hex)
        if seat not in self.manifest["seats"]:
            raise ValueError("no such seat")
        self.me, self.turns, self.turn = seat, turns, 1
        secret = bytes.fromhex(self.secret_hex)
        self.game = _Earth(self.manifest, self.rules, secret, seat)
        self.control = _Earth(control_manifest(self.manifest), self.rules, secret, seat)

    # ---- what the page shows ----
    def _num(self, v):
        return v / MICRO

    def menu(self):
        out = []
        for name, m in self.rules["menu"].items():
            if bool(m.get("regent_only")) != (self.me == REGENT):
                continue
            out.append({"name": name, "pool": m["pool"], "cost": m["cost"], "desk": m["desk"],
                        "params": m["params"], "target_key": m["target_key"], "automatic": m["automatic"],
                        "dice": m.get("dice"), "base_odds": m.get("base_odds"), "deal": bool(m.get("deal")),
                        "effects": [{"parameter": e["parameter"], "ratio_ppm": e["ratio_ppm"]} for e in m.get("effects", [])],
                        "param_options": ({p: sorted({k.split("|")[i] for k in m["effects_by"]["options"]})
                                           for i, p in enumerate(m["effects_by"]["param"])} if "effects_by" in m else {}),
                        "scaled": bool("effects_by" in m and m["effects_by"].get("scale_by")),
                        "effects_by": ({"param": m["effects_by"]["param"], "per": m["effects_by"]["per"],
                                        "options": {k: [{"parameter": e["parameter"], "ratio_ppm": e["ratio_ppm"]} for e in v]
                                                    for k, v in m["effects_by"]["options"].items()}}
                                       if "effects_by" in m else None)})
        return out

    def view(self):
        w = self.game.world
        pts = self.game.points()[self.me]
        countries = {}
        for c in w.countries:
            row = {}
            for k in SHOWN:
                pid = f"{c}.{k}"
                if pid in w.params and (c == self.me or w.params[pid]["visibility"] == "public"):
                    row[k] = self._num(w.values[pid])
            if f"{c}.oil_export_volume" in w.params:
                row["oil_export_volume"] = self._num(w.values[f"{c}.oil_export_volume"])
            countries[c] = row
        return {
            "turn": self.turn, "turns": self.turns, "done": self.turn > self.turns,
            "year": 2027 + 2 * (self.turn - 1), "seat": self.me, "regent": self.me == REGENT,
            "points": pts, "countries": countries, "country_order": w.countries,
            "world": {k: self._num(w.values[f"WORLD.{k}"]) for k in ("oil_price", "food_price")},
            "last": self.game.last_turn.get(self.me, []),
        }

    def check(self, note):
        """Preview a note: which lines are understood, what it costs, what would be dropped."""
        menu, st = self.rules["menu"], self.rules["settings"]
        actions, rejects = parse_note(note, menu, st, seat_is_regent=(self.me == REGENT))
        pts = self.game.points()[self.me]
        kept, dropped = trim_overspend(actions, pts, menu)
        spent = {}
        for a in actions:
            sp = menu[a["action"]]
            spent[sp["pool"]] = spent.get(sp["pool"], 0) + sp["cost"]
        return {"ok": len(actions), "rejects": rejects, "spent": spent, "points": pts,
                "dropped": [{"action": a["action"], "target": a["target"]} for a in dropped]}

    def suggest(self):
        """The note a scripted seat would write for this turn."""
        b = build_briefing(self.game.world, self.me, self.turn, self.game.points()[self.me],
                           self.game.last_turn.get(self.me, []))
        return self.game.seats[self.me].note(self.turn, b) if hasattr(self.game.seats[self.me], "note") else \
            ScriptedSeat(self.me, bytes.fromhex(self.manifest["master_seed_hex"]), self.rules["menu"],
                         is_regent=(self.me == REGENT)).note(self.turn, b)

    # ---- playing ----
    def play(self, note):
        if self.turn > self.turns:
            raise ValueError("the game is over")
        turn = self.turn
        before = dict(self.game.world.values)
        rec = self.game.step(turn, note)
        self.control.step(turn, note)
        self.turn += 1
        mine = []
        for r in sorted((r for r in rec["rulings"] if r["seat"] == self.me), key=lambda r: r["slot"]):
            row = {"action": r["action"], "target": r["target"], "possible": r["possible"],
                   "automatic": r["automatic"], "odds": r["odds"], "dice": r["dice"], "dc": r["dc"]}
            if r["possible"] and not r["automatic"]:
                raw, rolled = roll_raw(self.game.seeds.dice, turn, r["seat"], r["action"], r["target"],
                                       r["occurrence"], r["dice"], r["advantage"])
                row.update(kept=raw, rolled=rolled)
            mine.append(row)
        for o, row in zip([o for o in self.game.last_turn.get(self.me, [])], [m for m in mine if m["possible"]]):
            row["outcome"] = o["outcome"]
        for row in mine:
            row.setdefault("outcome", "impossible")
        w = self.game.world
        changes = []
        for pid, v in w.values.items():
            if v == before[pid]:
                continue
            p = w.params[pid]
            if p["owner"] != self.me and p["visibility"] != "public":
                continue
            rel = (v - before[pid]) / max(abs(before[pid]), 1)
            changes.append({"parameter": pid, "before": self._num(before[pid]), "after": self._num(v), "rel": rel})
        changes.sort(key=lambda c: -abs(c["rel"]))
        events = [e for e in rec["events"] if e.get("seat") == self.me or e.get("seat") is None]
        return {"turn": turn, "mine": mine, "changes": changes[:14], "events": events}

    def final(self):
        g, c, w0 = self.game.world, self.control.world, self.game.start
        rows = []
        for code in g.world_countries if hasattr(g, "world_countries") else g.countries:
            gdp = f"{code}.gdp"
            rows.append({"country": code, "start": self._num(w0[gdp]), "game": self._num(g.values[gdp]),
                         "control": self._num(c.values[gdp]),
                         "unrest_game": self._num(g.values[f"{code}.unrest"]),
                         "unrest_control": self._num(c.values[f"{code}.unrest"])})
        return {"rows": rows, "seat": self.me, "game_head": self.game.head, "control_head": self.control.head,
                "ledger_entries": len(self.game.ledger.entries)}

    def export(self):
        """Everything needed to check the game later; the organiser secret is revealed in it."""
        return canonical({"manifest": self.manifest, "organiser_secret": self.secret_hex,
                          "turns_played": self.turn - 1, "game_head": self.game.head,
                          "records": self.game.records, "ledger": self.game.ledger.entries}).decode("ascii")


# ---- thin JSON wrappers, easiest to call from JavaScript ----
_S = None


def new_game(countries, seat, turns):
    global _S
    _S = Session(int(countries), seat, int(turns))
    return json.dumps({"menu": _S.menu(), "view": _S.view(), "code": _S.me})


def view():
    return json.dumps(_S.view())


def check(note):
    return json.dumps(_S.check(note))


def suggest():
    return _S.suggest()


def play(note):
    r = _S.play(note)
    return json.dumps({"result": r, "view": _S.view(), "final": _S.final() if _S.turn > _S.turns else None})


def export():
    return _S.export()
