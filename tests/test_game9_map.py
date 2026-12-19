"""Game 9 (test branch): the simple map (coasts, borders, oil), sea access, port leases, reach rules, equal start."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, session
from many_earths.canon import MICRO, canonical

M, S = "77" * 32, "88" * 32
# X01 landlocked between X02 and X03; X02, X03, X04 coastal; X04 borders no one (an island) and has oil
MAP = {"countries": {"X01": {"coast": False, "borders": ["X02", "X03"], "oil": False},
                     "X02": {"coast": True, "borders": ["X01", "X03"], "oil": False},
                     "X03": {"coast": True, "borders": ["X01", "X02"], "oil": True},
                     "X04": {"coast": True, "borders": [], "oil": False}}}


def brief(p):
    return json.loads(p.split("```json\n", 1)[1].split("\n```", 1)[0])


def game(turns=3, **kw):
    kw.setdefault("map", MAP)
    return session.Session(4, "X01", turns, M, S, ai_seats=["X02", "X03", "X04"], conflict=True, **kw)


def ruled(s, seat, action):
    return [o for o in s.game.last_turn[seat] if o.get("action") == action]


class MapTests(unittest.TestCase):
    def test_checks(self):
        for bad in ({"countries": {}},
                    {"countries": dict(MAP["countries"], X01={"coast": False, "borders": ["X02"], "oil": False})},
                    {"countries": dict(MAP["countries"], X04={"coast": "yes", "borders": [], "oil": False})}):
            with self.assertRaises(ValueError):
                game(map=bad)
        m = game().manifest
        bad = json.loads(json.dumps(m))
        bad["map"]["countries"]["X04"]["borders"] = ["X01"]      # one-sided border
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(bad, bytes.fromhex(S))
        self.assertNotIn("map", session.Session(4, "X01", 2, M, S).manifest)

    def test_reach_rules(self):
        s = game()
        w = s.game.world
        self.assertEqual((w.values["X01.sea_access"], w.values["X04.sea_access"]), (0, MICRO))
        s.play("TURN 1\nACTION blockade target=X04\nACTION trade_deal partner=X04 gives=grain gets=oil\n",
               {"X04": "TURN 1\nACTION trade_deal partner=X01 gives=oil gets=grain\n",
                "X02": "TURN 1\nACTION blockade target=X04\n", "X03": "TURN 1\n"}, {})
        self.assertFalse(any(o.get("outcome") not in ("impossible", "void") for o in ruled(s, "X01", "blockade")))
        self.assertIn("sea", json.dumps(ruled(s, "X01", "blockade")))
        self.assertTrue(all(o.get("outcome") != "impossible" for o in ruled(s, "X02", "blockade")))
        b = brief(s.prompt("X01"))["map"]
        self.assertIn("cannot ship by sea", " ".join(b["you"]))
        self.assertEqual(b["countries"]["X04"]["borders"], [])

    def test_port_lease_opens_the_sea(self):
        s = game()
        s.play("TURN 1\nACTION port_lease partner=X02\n",
               {"X02": "TURN 1\nACTION port_lease partner=X01\n", "X03": "TURN 1\n", "X04": "TURN 1\n"}, {})
        self.assertEqual(s.game.world.values["X01.sea_access"], MICRO)
        s.play("TURN 2\nACTION port_lease partner=X04\n",
               {"X04": "TURN 2\nACTION port_lease partner=X01\n", "X02": "TURN 2\n", "X03": "TURN 2\n"}, {})
        self.assertTrue(all(o.get("outcome") == "impossible" for o in ruled(s, "X01", "port_lease")))

    def test_two_landlocked_neighbours_cannot_lease(self):
        m = json.loads(json.dumps(MAP))
        m["countries"]["X02"]["coast"] = False             # Dredd (14796b8): X01 and X02 both landlocked
        s = game(map=m)
        s.play("TURN 1\nACTION port_lease partner=X02\n",
               {"X02": "TURN 1\nACTION port_lease partner=X01\n", "X03": "TURN 1\n", "X04": "TURN 1\n"}, {})
        self.assertEqual((s.game.world.values["X01.sea_access"], s.game.world.values["X02.sea_access"]), (0, 0))

    def test_only_a_landed_seizure_opens_the_sea(self):
        from many_earths.mapping import extra_entries
        s = game()
        self.assertEqual(len(extra_entries("seize_territory", "X01", "X02", s.game.world)), 1)
        self.assertEqual(extra_entries("seize_territory", "X02", "X03", s.game.world), [])   # already at sea
        landed = set()
        for k in range(12):                                   # a failed seizure grants nothing
            s = session.Session(4, "X01", 2, f"{k + 10:02d}" * 32, S, ai_seats=["X02", "X03", "X04"], conflict=True,
                                map=MAP)
            s.play("TURN 1\nACTION seize_territory target=X02\n",
                   {"X02": "TURN 1\n", "X03": "TURN 1\n", "X04": "TURN 1\n"}, {})
            o = ruled(s, "X01", "seize_territory")[0]
            got = s.game.world.values["X01.sea_access"]
            if o["outcome"] not in ("success", "strong", "partial"):
                self.assertEqual(got, 0, o)
            landed.add(o["outcome"])
        self.assertTrue(landed - {"success", "strong", "partial"}, landed)

    def test_equal_start(self):
        s = game(start="equal")
        w = s.game.world
        for pid in ("gdp", "population", "industry", "military_spending"):
            self.assertEqual(len({w.values[f"{c}.{pid}"] for c in w.countries}), 1, pid)
        oil = {c: w.values[f"{c}.oil_export_volume"] for c in w.countries}
        self.assertEqual([c for c, v in oil.items() if v > 0], ["X03"])

    def test_replay(self):
        s = game(turns=2, start="equal")
        for t in (1, 2):
            s.play(f"TURN {t}\nACTION port_lease partner=X03\n",
                   {"X03": f"TURN {t}\nACTION port_lease partner=X01\n", "X02": f"TURN {t}\n", "X04": f"TURN {t}\n"}, {})
        d = Path(tempfile.mkdtemp()) / "earth"
        d.mkdir(parents=True)
        for rec in s.game.records:
            (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
        g = engine.run_game(d.parent, s.manifest, S, None, "earth", 0)
        self.assertEqual(g.ledger.head, s.game.ledger.head)


if __name__ == "__main__":
    unittest.main()
