"""The minimal conflict record (test branch, Dredd plan item 3). Off by default."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import conflict, engine, session
from many_earths.canon import MICRO

M, S = "11" * 32, "22" * 32
WAR = {"start": {"parties": ["X02", "X01"], "status": "active_war", "intensity": 2}}


def brief(p):
    return json.loads(p.split("```json\n", 1)[1].split("\n```", 1)[0])


def entries(s, cause, turn=None):
    return [e for e in s.game.ledger.entries if e["cause_type"] == cause and (turn is None or e["turn"] == turn)]


class ConflictTests(unittest.TestCase):
    def test_base_unchanged_when_off(self):
        s = session.Session(5, "X01", 2, M, S)
        self.assertNotIn("conflict", s.manifest)
        self.assertNotIn("conflict", s.rules)
        self.assertFalse(any(k.startswith("CONFLICT.") for k in s.game.world.params))
        self.assertNotIn("conflicts", brief(s.prompt("X01")))
        self.assertNotIn("conflicts", s.view())

    def test_on_with_no_start_is_all_peace(self):
        s = session.Session(5, "X01", 2, M, S, conflict=True)
        self.assertEqual(s.manifest["conflict"]["start"], None)
        self.assertEqual(s.conflicts()["records"], [])
        self.assertEqual(len([k for k in s.game.world.params if k.startswith("CONFLICT.")]), 10 * 3)

    def test_start_validation_and_manifest_check(self):
        for bad in ({"parties": ["X01", "X01"], "status": "dispute", "intensity": 0},
                    {"parties": ["X01", "REGENT"], "status": "dispute", "intensity": 0},
                    {"parties": ["X01", "X02"], "status": "active_war", "intensity": 0},
                    {"parties": ["X01", "X02"], "status": "dispute", "intensity": 3},
                    {"parties": ["X01", "X02"], "status": "settled", "intensity": 0},
                    {"parties": ["X01", "X02"], "status": "active_war", "intensity": 9}):
            with self.assertRaises(ValueError):
                engine.make_manifest("t", 5, 2, M, S, conflict={"start": bad})
        m = engine.make_manifest("t", 5, 2, M, S, conflict=WAR)
        engine.check_manifest(m, bytes.fromhex(S))
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(dict(m, conflict=dict(m["conflict"], rules_sha256="0" * 64)), bytes.fromhex(S))
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(dict(m, conflict={"start": "war"}), bytes.fromhex(S))

    def test_a_starting_war_drifts_both_sides_by_intensity(self):
        s = session.Session(5, "X03", 2, M, S, conflict=WAR)
        self.assertEqual(s.conflicts()["records"],
                         [{"parties": ["X01", "X02"], "status": "active_war", "intensity": 2, "started_turn": 0}])
        gdp1 = s.game.world.values["X01.gdp"]
        s.play("")
        war = entries(s, "war", 1)
        self.assertEqual(sorted({e["parameter"].split(".")[0] for e in war}), ["X01", "X02"])
        e = next(e for e in war if e["parameter"] == "X01.gdp")
        self.assertEqual(e["change"], gdp1 * -5000 * 2 // MICRO)
        self.assertTrue(all(e["actor"] is None for e in war))

    def test_a_landed_operation_starts_a_war(self):
        s = session.Session(5, "X02", 6, M, S, conflict=True)       # X02 has the military points for it
        k = conflict.pid("X02", "X03", "status")
        turn = 0
        while s.game.world.values[k] != 2 * MICRO and turn < 6:   # dice are seeded: the same on every machine
            turn += 1
            s.play("ACTION military_operation target=X03\n")
        self.assertEqual(conflict.STATUSES[s.game.world.values[k] // MICRO], "active_war")
        started = s.game.world.values[conflict.pid("X02", "X03", "started")] // MICRO
        self.assertTrue(1 <= started <= turn)
        st = [e for e in entries(s, "conflict") if "X02_X03" in e["parameter"]]
        self.assertTrue(st and all(e["actor"] in ("X02", "X03") for e in st))
        self.assertTrue(1 * MICRO <= s.game.world.values[conflict.pid("X02", "X03", "intensity")] <= 5 * MICRO)

    def test_step_rules_directly(self):
        class W:
            countries = ["X01", "X02", "X03"]
            params, values = {}, {}
        w = W()
        conflict.add_params(w, {"start": {"parties": ["X01", "X02"], "status": "active_war", "intensity": 5}})
        snap = dict(w.values)
        out = []
        r = lambda seat, action, target: {"seat": seat, "action": action, "target": target, "possible": True}
        conflict.step([(r("X01", "military_operation", "X02"), "strong")], snap, w, lambda **f: out.append(f), 3)
        self.assertFalse([e for e in out if e["cause_type"] == "conflict"])      # capped at 5, no change
        out.clear()
        conflict.step([(r("X01", "propose_ceasefire", "X02"), "automatic"),
                       (r("X02", "propose_ceasefire", "X01"), "automatic"),
                       (r("X03", "impose_sanctions", "X01"), "success")], snap, w, lambda **f: out.append(f), 3)
        ch = {e["parameter"]: e["change"] for e in out if e["cause_type"] == "conflict"}
        self.assertEqual(ch[conflict.pid("X01", "X02", "status")], (3 - 2) * MICRO)     # war -> ceasefire
        self.assertEqual(ch[conflict.pid("X01", "X02", "intensity")], -5 * MICRO)
        self.assertEqual(ch[conflict.pid("X01", "X03", "status")], 1 * MICRO)           # dispute
        w.values[conflict.pid("X01", "X02", "status")] = 3 * MICRO
        out.clear()
        conflict.step([(r("X02", "propose_treaty", "X01"), "automatic")], dict(w.values), w,
                      lambda **f: out.append(f), 4)
        self.assertEqual([e["change"] for e in out if e["cause_type"] == "conflict"], [1 * MICRO])  # settled
        w.values[conflict.pid("X01", "X03", "status")] = 1 * MICRO                    # a dispute (sanctions only)
        out.clear()
        conflict.step([(r("X03", "propose_treaty", "X01"), "automatic")], dict(w.values), w,
                      lambda **f: out.append(f), 4)
        self.assertEqual([e["change"] for e in out if e["cause_type"] == "conflict"], [3 * MICRO])  # dispute -> settled
        w.values[conflict.pid("X01", "X03", "status")] = 0
        out.clear()
        conflict.step([(r("X01", "military_operation", "X02"), "failure")], dict(w.values), w,
                      lambda **f: out.append(f), 5)
        self.assertEqual(out, [])                                                       # a miss changes nothing

    def test_pairs_stay_out_of_the_world_data_map(self):
        s = session.Session(5, "X01", 2, M, S, conflict=WAR)
        self.assertNotIn("CONFLICT", json.dumps(brief(s.prompt("X01"))["world_data"]))
        self.assertEqual(len(brief(s.prompt("X01"))["conflicts"]["records"]), 1)

    def test_session_matches_the_engine_with_conflict_on(self):
        s = session.Session(5, "X02", 4, M, S, conflict=WAR)
        for _ in range(4):
            s.play(s.suggest())
        m = engine.make_manifest("web", 5, 4, M, S, conflict=WAR)
        tmp = Path(tempfile.mkdtemp())
        g = engine.run_game(tmp / "a", m, S, engine.default_seat_factory, "earth", 0)
        c = engine.run_game(tmp / "b", engine.control_manifest(m), S, engine.default_seat_factory, "control", 0)
        self.assertEqual(s.game.ledger.head, g.ledger.head)
        self.assertEqual(s.control.ledger.head, c.ledger.head)


if __name__ == "__main__":
    unittest.main()
