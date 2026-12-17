import unittest

from many_earths.canon import MICRO
from many_earths.ledger import Ledger
from many_earths.propagation import Graph, propagate
from many_earths.rules_load import load_rules
from many_earths.world import build_toy_world

R = load_rules()
SEED = bytes.fromhex("44" * 32)


class Harness:
    def __init__(self, n=3, graph=None, settings=None):
        self.world = build_toy_world(n, SEED)
        self.graph = Graph(graph or R["graph"])
        self.settings = settings or R["settings"]
        self.pending, self.queue = [], []

    def new_entry(self, **f):
        e = {"entry": len(self.pending) + 1, "turn": 1, **f}
        self.pending.append(e)
        return e

    def run(self, param, change, turn=1):
        seed = self.new_entry(kind="change", parameter=param, change=change, cause_type="move",
                              caused_by=None, actor="X01", roll=None, land_turn=None)
        snap = self.world.clone_values()
        propagate([(seed, 0)], snap, self.world, self.graph, turn, self.new_entry, self.queue, self.settings)
        return self.pending


class PropagationTests(unittest.TestCase):
    def test_oil_shock_reaches_food_price_and_unrest(self):
        h = Harness()
        cut = -h.world.values["X01.oil_export_volume"] // 5
        out = h.run("X01.oil_export_volume", cut)
        params = [e["parameter"] for e in out if e["kind"] == "change"]
        self.assertIn("WORLD.oil_price", params)
        self.assertIn("WORLD.food_price", params)
        self.assertIn("X02.unrest", params)
        oil = next(e for e in out if e["parameter"] == "WORLD.oil_price")
        self.assertGreater(oil["change"], 0)            # less oil, higher price
        self.assertEqual(oil["caused_by"], 1)           # points back to the seed entry
        self.assertTrue(all(e["actor"] == "X01" for e in out))  # the actor carries through

    def test_delayed_effects_are_scheduled_then_keep_propagating(self):
        h = Harness(settings={**R["settings"], "floor_ppm": 1})
        cut = -h.world.values["X01.oil_export_volume"] // 5
        out = h.run("X01.oil_export_volume", cut)
        sched = [e for e in out if e["kind"] == "scheduled"]
        self.assertTrue(sched and all(e["land_turn"] == 2 for e in sched))
        self.assertEqual(len(h.queue), len(sched))
        # next turn: land one and keep going (gdp -> military_spending is immediate)
        q = h.queue[0]
        h2 = Harness(settings={**R["settings"], "floor_ppm": 1})
        h2.pending, h2.queue = [], []
        landed = h2.new_entry(kind="change", parameter=q["parameter"], change=q["change"], cause_type="delayed",
                              caused_by=q["scheduled"], actor=q["actor"], roll=None, land_turn=None)
        snap = h2.world.clone_values()
        self.assertEqual(q["depth"], 4)  # depth carries across the delay
        propagate([(landed, 1)], snap, h2.world, h2.graph, 2, h2.new_entry, h2.queue, h2.settings)
        self.assertTrue(any(e["parameter"].endswith(".military_spending") for e in h2.pending),
                        "a delayed effect must feed its own knock-on links when it lands")

    def test_depth_limit_stops_chains(self):
        h = Harness(settings={**R["settings"], "max_depth": 1})
        out = h.run("X01.oil_export_volume", -h.world.values["X01.oil_export_volume"] // 5)
        params = [e["parameter"] for e in out]
        self.assertIn("WORLD.oil_price", params)
        self.assertNotIn("WORLD.food_price", params)

    def test_small_effects_are_dropped_below_the_floor(self):
        h = Harness(settings={**R["settings"], "floor_ppm": 900_000})
        out = h.run("X01.oil_export_volume", -h.world.values["X01.oil_export_volume"] // 5)
        self.assertEqual([e for e in out if e["cause_type"] == "propagation"], [])

    def test_zero_valued_target_is_skipped_not_divided(self):
        h = Harness()
        h.world.values["WORLD.oil_price"] = 0
        out = h.run("X01.oil_export_volume", -h.world.values["X01.oil_export_volume"] // 5)
        self.assertNotIn("WORLD.oil_price", [e["parameter"] for e in out])

    def test_cycles_terminate(self):
        loop = [{"from": "gdp", "to": "unrest", "strength_ppm": 900000, "delay": 0, "scope": "same"},
                {"from": "unrest", "to": "gdp", "strength_ppm": 900000, "delay": 0, "scope": "same"}]
        h = Harness(graph=loop, settings={**R["settings"], "floor_ppm": 1})
        out = h.run("X01.gdp", h.world.values["X01.gdp"] // 10)
        self.assertLessEqual(len(out), 1 + R["settings"]["max_depth"])

    def test_bounds_clamp_and_report_the_real_change(self):
        w = build_toy_world(3, SEED)
        lo = w.params["WORLD.oil_price"]["min"]
        w.values["WORLD.oil_price"] = lo + 5
        actual = w.apply("WORLD.oil_price", -10 * MICRO)
        self.assertEqual(actual, -5)
        self.assertEqual(w.values["WORLD.oil_price"], lo)


if __name__ == "__main__":
    unittest.main()
