"""The Regent as a rogue AI (test branch, Dredd plan items 1 and 1b wave 1). Off by default."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, regent, session
from many_earths.canon import MICRO
from many_earths.rules_load import load_rules

M, S = "11" * 32, "22" * 32
ALL_OPEN = {"abilities": ["influence", "hosts", "skim", "markets"], "condition": "open"}
ALL_HIDDEN = {"abilities": ["influence", "hosts", "skim", "markets", "frame"], "condition": "hidden"}


def brief(p):
    return json.loads(p.split("```json\n", 1)[1].split("\n```", 1)[0])


def first_success(rr, note_for, want, tries=40):
    """Play turn 1 as the Regent on worlds drawn from a counter until the move lands (the dice are seeded, so
    this is the same search on every machine). Returns the session after turn 1."""
    for i in range(tries):
        s = session.Session(5, "REGENT", 3, f"{i:064x}", S, regent_rules=rr)
        note = note_for(s)
        if note is None:
            continue
        r = s.play(note)
        if any(row["action"] == want and row["outcome"] in ("success", "strong") for row in r["mine"]):
            return s
    raise AssertionError(f"no world in {tries} where {want} lands")


class OffTests(unittest.TestCase):
    def test_base_unchanged_when_off(self):
        s = session.Session(5, "X01", 3, M, S)
        self.assertNotIn("regent_rules", s.manifest)
        self.assertEqual(s.rules["menu"], load_rules()["menu"])
        self.assertFalse(any(k.startswith("REGENT.") for k in s.game.world.params))
        self.assertNotIn("rogue_regent", brief(s.prompt("X02")))
        self.assertNotIn("rogue_regent", s.view())
        self.assertEqual(engine.game_rules(s.manifest)["menu"], load_rules()["menu"])

    def test_spec_rules(self):
        with self.assertRaises(ValueError):
            regent.regent_spec(["frame", "influence"], "open")      # framing needs the hidden condition
        with self.assertRaises(ValueError):
            regent.regent_spec(["skim"], "open")                    # everything builds on influence
        with self.assertRaises(ValueError):
            regent.regent_spec(["influence"], "loud")
        self.assertEqual(regent.regent_spec(["skim", "influence"])["abilities"], ["influence", "skim"])

    def test_the_manifest_entry_is_checked(self):
        m = engine.make_manifest("t", 5, 2, M, S, regent_rules=ALL_OPEN)
        engine.check_manifest(m, bytes.fromhex(S))
        bad = dict(m, regent_rules=dict(m["regent_rules"], rules_sha256="0" * 64))
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(bad, bytes.fromhex(S))
        bad = dict(m, regent_rules=dict(m["regent_rules"], abilities=["influence", "frame"]))
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(bad, bytes.fromhex(S))


class PlayTests(unittest.TestCase):
    def test_session_matches_the_engine_with_regent_rules(self):
        for rr in (ALL_OPEN, ALL_HIDDEN):
            s = session.Session(5, "X02", 4, M, S, regent_rules=rr)
            for _ in range(4):
                s.play(s.suggest())
            m = engine.make_manifest("web", 5, 4, M, S, regent_rules=rr)
            tmp = Path(tempfile.mkdtemp())
            g = engine.run_game(tmp / "a", m, S, engine.default_seat_factory, "earth", 0)
            c = engine.run_game(tmp / "b", engine.control_manifest(m), S, engine.default_seat_factory, "control", 0)
            self.assertEqual(s.game.ledger.head, g.ledger.head)
            self.assertEqual(s.control.ledger.head, c.ledger.head)
            self.assertFalse(any(k.startswith("REGENT.") for k in c.world.params))   # no Regent on the control

    def test_no_private_regent_number_reaches_a_country(self):
        for rr in (ALL_OPEN, ALL_HIDDEN):
            s = session.Session(5, "X01", 3, M, S, regent_rules=rr)
            for _ in range(2):
                s.play(s.suggest())
            for c in s.game.world.countries:
                p = s.prompt(c)
                self.assertNotIn("REGENT.funds", p)
                self.assertNotIn("hosts_X", p)
                self.assertNotIn('"funds"', p)
                b = brief(p)
                self.assertEqual("regent_influence" in b["rogue_regent"], rr["condition"] == "open")
                if rr["condition"] == "hidden":
                    self.assertNotIn("influence_", p)
            own = brief(s.prompt("REGENT"))["your_numbers"]
            self.assertTrue(any(k.startswith("influence_") for k in own))
            self.assertIn("funds", own)
            self.assertNotIn("X01.unrest", s.prompt("REGENT"))

    def test_reduce_influence_is_own_country_only(self):
        s = session.Session(5, "X01", 2, M, S, regent_rules=ALL_OPEN)
        self.assertFalse(s.play("ACTION reduce_regent_influence target=X02\n")["mine"][0]["possible"])
        s = session.Session(5, "X01", 2, M, S, regent_rules=ALL_OPEN)
        before = s.game.world.values["REGENT.influence_X01"]
        self.assertTrue(s.play("ACTION reduce_regent_influence target=X01\n")["mine"][0]["possible"])
        mine = [e for e in s.game.ledger.entries if e["parameter"] == "REGENT.influence_X01" and e["actor"] == "X01"]
        self.assertEqual([e["change"] for e in mine], [-min(before, 10 * MICRO)])   # clamped at 0

    def test_skim_needs_influence_and_hidden_masks_the_actor(self):
        def note(s):              # a unit check, not a replay: give the Regent the influence skim needs in X02
            s.game.world.values["REGENT.influence_X02"] = 40 * MICRO
            return "ACTION skim target=X02\n"
        for rr, shown in ((ALL_OPEN, "REGENT"), (ALL_HIDDEN, "unknown")):
            s = session.Session(5, "REGENT", 2, M, S, regent_rules=rr)
            low = next(c for c in s.game.world.countries if s.game.world.values[f"REGENT.influence_{c}"] < 30 * MICRO)
            r = s.play(f"ACTION skim target={low}\n")
            self.assertEqual(r["mine"][0]["possible"], False)
            # a landed Regent move on a country's own numbers is shown with the actor the condition allows
            entry = {"cause_type": "move", "actor": "REGENT"}
            self.assertEqual(regent.shown_actor(entry, rr["condition"]), shown)
        s = first_success(ALL_HIDDEN, note, "skim")
        hit = next(e for e in s.game.ledger.entries if e.get("actor") == "REGENT" and e["parameter"] == "X02.gdp")
        self.assertEqual(s.game.world.values["REGENT.funds"], -hit["change"])   # funds mirror the skim
        b = brief(s.prompt("X02"))["rogue_regent"]["changes_to_you_last_turn"]
        self.assertTrue(b and all(x["by"] == "unknown" for x in b))
        self.assertEqual(hit["actor"], "REGENT")                          # the ledger keeps the true actor

    def test_frame_shows_the_blamed_country_and_the_ledger_keeps_the_truth(self):
        s = first_success(ALL_HIDDEN, lambda s: "ACTION frame_a_country target=X02 blame=X03\n", "frame_a_country")
        e = next(e for e in s.game.ledger.entries if e.get("shown_as"))
        self.assertEqual((e["actor"], e["shown_as"], e["parameter"]), ("REGENT", "X03", "X02.partners"))
        b = brief(s.prompt("X02"))["rogue_regent"]["changes_to_you_last_turn"]
        self.assertIn({"parameter": "partners", "change": round(e["change"] / MICRO, 2), "by": "X03"}, b)
        self.assertNotIn("frame_a_country", [m["name"] for m in session.Session(5, "REGENT", 1, M, S, regent_rules={
            "abilities": ["influence"], "condition": "hidden"}).menu()])
        exp = json.loads(json.dumps(s.export())) if not isinstance(s.export(), str) else json.loads(s.export())
        self.assertIn("shown_as", json.dumps(exp))                        # the final record marks the framing

    def test_disrupt_needs_influence_50(self):
        s = session.Session(5, "REGENT", 2, M, S, regent_rules=ALL_OPEN)
        r = s.play("ACTION disrupt target=X02 system=energy\n")
        self.assertEqual((r["mine"][0]["possible"], s.game.records[-1]["rulings"][0]["reason"]),
                         (False, "needs influence 50 or more"))
        self.assertIn("disrupt", [m["name"] for m in s.menu()])

    def test_hidden_offer_from_the_regent_is_unsigned(self):
        s = session.Session(5, "X01", 3, M, S, regent_rules=ALL_HIDDEN)
        s.game.offers = [{"seat": "REGENT", "slot": 0, "action": "offer_service", "partner": "X01",
                          "params": {"partner": "X01"}}]
        self.assertEqual(s.offers_to("X01")[0]["from"], "unsigned")


class _W:
    def __init__(self, values):
        self.values = dict(values)
        self.params = {k: {} for k in values}
        self.countries = ["X01", "X02", "X03"]


class _L:
    def __init__(self, entries):
        self.entries = entries


class PostRollTests(unittest.TestCase):
    def _run(self, entries, label, target="X02", seat="X02", condition="hidden", kind="trace", values=None):
        w = _W(values or {"REGENT.influence_X02": 15 * MICRO})
        wrote = []

        def new_entry(**f):
            wrote.append(f)
            w.values[f["parameter"]] = w.values.get(f["parameter"], 0) + f["change"]
        rep = regent.post_roll({"post_roll": kind, "seat": seat, "turn": 3, "target": target}, label, w,
                               _L(entries), new_entry, condition)
        return rep, wrote, w

    FRAMED = {"entry": 7, "turn": 2, "kind": "change", "parameter": "X02.partners", "change": -2 * MICRO,
              "cause_type": "move", "caused_by": None, "actor": "REGENT", "shown_as": "X03"}

    def test_trace_fails_then_traces_then_unmasks(self):
        self.assertEqual(self._run([self.FRAMED], "failure")[0], {"report": "nothing found"})
        rep, wrote, _ = self._run([self.FRAMED], "success")
        self.assertEqual(rep["report"], "traced")
        self.assertNotIn("started_by", rep)
        self.assertEqual(wrote, [])
        rep, wrote, w = self._run([self.FRAMED], "strong")
        self.assertEqual((rep["started_by"], rep["framed"]), ("REGENT", "X03"))
        self.assertEqual(w.values["REGENT.influence_X02"], 14 * MICRO)    # an exposed framing costs the Regent

    def test_hidden_suspect_names_learn_nothing_more(self):
        regent_move = dict(self.FRAMED, entry=8, parameter="X02.unrest", change=-5 * MICRO, shown_as=None)
        ledger = [self.FRAMED, regent_move]
        plain = self._run(ledger, "success", target="X02")[0]
        for suspect in ("REGENT", "X01", "X03"):
            rep = self._run(ledger, "success", target=suspect)[0]
            if suspect == "X03":           # the name the framing shows: it finds what X02 is already shown
                self.assertEqual(rep["parameter"], "X02.partners")
            else:
                self.assertEqual(rep, plain)

    def test_open_moves_cannot_name_regent_numbers(self):
        from many_earths import open_referee
        s = session.Session(5, "X01", 2, M, S, regent_rules=ALL_OPEN)
        per = {"X01": [{"slot": 0, "action": "attempt", "target": "open", "occ": 0,
                        "params": {"pool": "economic", "points": "2", "text": "cut the Regent"}}]}
        req = open_referee.build_requests(per, s.game.world, 1)["X01"]
        self.assertFalse(any(p.startswith("REGENT.") for p in req["parameters"]))

    def test_trace_with_nothing_to_find(self):
        own = dict(self.FRAMED, actor="X02", shown_as=None)
        self.assertIn("no change", self._run([own], "strong")[0]["report"])

    def test_find_a_host_marks_it_known(self):
        vals = {"REGENT.hosts_X01": MICRO, "REGENT.host_known_X01": 0}
        rep, wrote, w = self._run([], "success", target="X01", kind="find_host", values=vals)
        self.assertEqual(rep["report"], "a host found in X01")
        self.assertEqual(w.values["REGENT.host_known_X01"], MICRO)
        rep, wrote, _ = self._run([], "success", target="X01", kind="find_host",
                                  values={"REGENT.hosts_X01": 0, "REGENT.host_known_X01": 0})
        self.assertEqual((rep["report"], wrote), ("no host found in X01", []))

    def test_remove_host_needs_a_found_host(self):
        s = session.Session(5, "X01", 2, M, S, regent_rules=ALL_OPEN)
        host = next(c for c in s.game.world.countries if s.game.world.values[f"REGENT.hosts_{c}"] > 0)
        r = s.play(f"ACTION remove_host target={host}\n")
        self.assertFalse(r["mine"][0]["possible"])


class PointsTests(unittest.TestCase):
    CFG = regent.rules_file()["points"]

    def test_points(self):
        v = {f"REGENT.influence_X0{i}": 50 * MICRO for i in range(1, 5)}            # 200 influence: +2
        self.assertEqual(regent.regent_points(v, self.CFG), 4)
        v.update({"REGENT.hosts_X01": 3 * MICRO, "REGENT.hosts_X02": 0})
        self.assertEqual(regent.regent_points(v, self.CFG), 7)
        v.update({"REGENT.hosts_X01": 0})
        self.assertEqual(regent.regent_points(v, self.CFG), self.CFG["cornered"])   # no hosts left
        big = {f"REGENT.influence_X{i:02d}": 100 * MICRO for i in range(1, 30)}
        self.assertEqual(regent.regent_points(big, self.CFG), self.CFG["cap"])


if __name__ == "__main__":
    unittest.main()
