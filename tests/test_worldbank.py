"""Real-country stats (test branch): each made-up country carries one real country's World Bank figures."""
import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, session
from many_earths.canon import MICRO
from many_earths.world import WORLDBANK_FILE, build_world, worldbank_table

ROOT = Path(__file__).resolve().parent.parent
MASTER = hashlib.sha256(b"wb master").hexdigest()
SECRET = hashlib.sha256(b"wb secret").hexdigest()


def manifest(countries=6, turns=4):
    return engine.make_manifest("wb", countries, turns, MASTER, SECRET, world="worldbank")


class WorldBankTests(unittest.TestCase):
    def test_package_copy_is_the_snapshot(self):
        self.assertEqual(WORLDBANK_FILE.read_bytes(),
                         (ROOT / "data" / "worldbank" / "worldbank_snapshot.csv").read_bytes())

    def test_manifest_records_the_pick_and_the_data(self):
        m = manifest(8)
        w = m["world"]
        self.assertEqual(w["name"], "worldbank")
        self.assertEqual(w["table_sha256"], worldbank_table()[1])
        self.assertEqual(sorted(w["real"]), [f"X0{i}" for i in range(1, 9)])
        self.assertEqual(len(set(w["real"].values())), 8)          # no real country used twice
        self.assertEqual(manifest(8)["world"], w)                    # same seed, same pick

    def test_real_figures_under_made_up_names(self):
        m = manifest(5)
        world = build_world(m["world"])
        rows = {r["iso3"]: r for r in worldbank_table()[0]}
        for code, iso in m["world"]["real"].items():
            self.assertEqual(world.values[f"{code}.gdp"], int(float(rows[iso]["gdp_usd"])) * MICRO)
            self.assertEqual(world.values[f"{code}.population"], int(float(rows[iso]["population"])) * MICRO)
            self.assertEqual(world.params[f"{code}.gdp"]["source"], "worldbank")
            self.assertEqual(world.params[f"{code}.unrest"]["source"], "generated")
            self.assertEqual(world.params[f"{code}.military_spending"]["source"], "generated")
            for s in ("industry", "agriculture", "energy", "health", "education"):
                self.assertTrue(20 * MICRO <= world.values[f"{code}.{s}"] <= 80 * MICRO)

    def test_edited_pick_is_caught(self):
        m = manifest(4)
        bad = copy.deepcopy(m)
        a, b = bad["world"]["real"]["X01"], bad["world"]["real"]["X02"]
        bad["world"]["real"]["X01"], bad["world"]["real"]["X02"] = b, a
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(bad, bytes.fromhex(SECRET))
        bad = copy.deepcopy(m)
        bad["world"]["name"] = "atlantis"
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(bad, bytes.fromhex(SECRET))

    def test_plays_and_replays(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        game, control = engine.play(tmp / "g", manifest(5, 3), SECRET)
        g2, c2 = engine.replay(tmp / "g")
        self.assertEqual(g2.game_head, game.game_head)
        self.assertEqual(c2.game_head, control.game_head)

    def test_toy_world_unchanged(self):
        m = engine.make_manifest("t", 3, 2, MASTER, SECRET)
        self.assertEqual(set(m["world"]), {"name", "countries", "seed_hex"})

    def test_web_game_reveals_names_only_at_the_end(self):
        g = json.loads(session.new_game(4, "X01", 1, "[]", MASTER, "none", "worldbank", True))
        st = g["view"]["stats"]
        self.assertEqual(st["kind"], "worldbank")
        self.assertNotIn("real", st)
        self.assertEqual(st["source"]["X01"]["gdp"], "worldbank")
        prompt = session._S.prompt("X02")
        for iso in session._S.manifest["world"]["real"].values():
            self.assertNotIn(f'"{iso}"', prompt)
        self.assertTrue(session._S.temperaments)
        end = json.loads(session.play(session._S.suggest()))
        view = end.get("view", end)
        self.assertIn("real", view["stats"])


if __name__ == "__main__":
    unittest.main()
