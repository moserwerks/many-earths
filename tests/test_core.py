import unittest

from many_earths import canon, seeds
from many_earths.canon import MICRO, round_div
from many_earths.ledger import GENESIS, Ledger, LedgerError, verify_chain
from many_earths.points import compute_points
from many_earths.rules_load import load_rules
from many_earths.world import build_toy_world

MASTER = bytes.fromhex("11" * 32)
SECRET = bytes.fromhex("22" * 32)


class CanonTests(unittest.TestCase):
    def test_floats_are_refused(self):
        with self.assertRaises(TypeError):
            canon.canonical({"a": 1.5})
        with self.assertRaises(TypeError):
            canon.canonical({"a": [1, {"b": 2.0}]})

    def test_key_order_does_not_matter(self):
        self.assertEqual(canon.canonical({"b": 1, "a": 2}), canon.canonical({"a": 2, "b": 1}))
        self.assertEqual(canon.canonical({"a": 2, "b": 1}), b'{"a":2,"b":1}')

    def test_round_half_away_from_zero(self):
        self.assertEqual([round_div(n, 2) for n in (5, 3, 1, -1, -3, -5)], [3, 2, 1, -1, -2, -3])
        self.assertEqual(round_div(7, 3), 2)
        self.assertEqual(round_div(-7, 3), -2)


class LedgerTests(unittest.TestCase):
    def make(self, n=5):
        led = Ledger()
        for i in range(1, n + 1):
            led.append({"entry": i, "turn": 1, "kind": "change", "parameter": "X01.gdp", "change": i,
                        "cause_type": "move", "caused_by": None, "actor": "X01", "roll": None, "land_turn": None})
        return led

    def test_chain_verifies(self):
        led = self.make()
        self.assertEqual(verify_chain(led.entries), led.head)
        self.assertEqual(led.entries[0]["prev_hash"], GENESIS)

    def test_tampering_breaks_the_chain(self):
        led = self.make()
        led.entries[2]["change"] = 999
        with self.assertRaises(LedgerError):
            verify_chain(led.entries)

    def test_dropping_an_entry_breaks_the_chain(self):
        led = self.make()
        with self.assertRaises(LedgerError):
            verify_chain(led.entries[:1] + led.entries[2:])

    def test_out_of_order_id_is_refused(self):
        led = self.make(2)
        with self.assertRaises(LedgerError):
            led.append({"entry": 9, "turn": 1, "kind": "change", "parameter": "x", "change": 1,
                        "cause_type": "move", "caused_by": None, "actor": None, "roll": None, "land_turn": None})


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.s = seeds.Seeds(MASTER, SECRET)

    def test_uniform_in_range_and_unbiased_enough(self):
        counts = [0] * 7
        for i in range(7000):
            counts[seeds.uniform(self.s.dice, f"t{i}", 7)] += 1
        self.assertTrue(all(800 < c < 1200 for c in counts), counts)

    def test_organiser_secret_changes_the_dice_but_not_the_seating(self):
        other = seeds.Seeds(MASTER, bytes.fromhex("33" * 32))
        self.assertEqual(self.s.assign, other.assign)
        self.assertNotEqual(self.s.dice, other.dice)

    def test_seating_gives_each_model_each_seat_once(self):
        models = [f"m{i}" for i in range(5)]
        seats = [f"X0{i}" for i in range(1, 6)]
        held = {m: set() for m in models}
        for run in range(5):
            for seat, m in seeds.seating(self.s.assign, models, seats, run).items():
                held[m].add(seat)
        self.assertTrue(all(len(v) == 5 for v in held.values()))

    def test_seating_with_more_seats_than_models_repeats_models(self):
        got = seeds.seating(self.s.assign, ["a", "b"], [f"S{i}" for i in range(5)], 0)
        self.assertEqual(set(got.values()), {"a", "b"})


class PointsTests(unittest.TestCase):
    def setUp(self):
        self.cfg = load_rules()["points"]

    def vals(self, gdp, wf, mil, partners):
        return {"C.gdp": gdp * MICRO, "C.workforce": wf * MICRO, "C.military_spending": mil * MICRO,
                "C.partners": partners * MICRO}

    def test_worked_example_from_the_mechanics(self):
        p = compute_points(self.vals(10**12, 50_000_000, 30 * 10**9, 40), "C", self.cfg)
        self.assertEqual(p, {"economic": 8, "military": 5, "diplomatic": 5})

    def test_small_and_large_economies(self):
        small = compute_points(self.vals(20 * 10**9, 5_000_000, 10**9, 5), "C", self.cfg)
        large = compute_points(self.vals(25 * 10**12, 780_000_000, 10**11, 90), "C", self.cfg)
        self.assertEqual(small["economic"], 4)
        self.assertEqual(large["economic"], 10)  # capped

    def test_points_never_go_below_the_base(self):
        tiny = compute_points(self.vals(10**9, 10**5, 10**6, 0), "C", self.cfg)
        self.assertEqual(tiny, {"economic": 2, "military": 2, "diplomatic": 2})

    def test_rounding_is_half_up(self):
        # 2 * log10(x) = 0.5 exactly would need x = 10**0.25; check a value that rounds up at .5 via weight 1
        from many_earths.points import _bonus
        self.assertEqual(_bonus(10**3, 1, 1), 3)
        self.assertEqual(_bonus(5, 1, 1), 1)  # 0.699 rounds up
        self.assertEqual(_bonus(3, 1, 1), 0)  # 0.477 rounds down

    def test_regent_pool(self):
        self.assertEqual(compute_points({}, "REGENT", self.cfg, regent=True), {"regent": 3})



if __name__ == "__main__":
    unittest.main()


class PlayerGuideTests(unittest.TestCase):
    def test_a_briefing_holds_only_what_the_guide_says(self):
        from many_earths.briefing import build_briefing
        from many_earths.player_guide import BRIEFING_KEYS
        w = build_toy_world(3, bytes.fromhex("55" * 32))
        for seat in ("X01", "REGENT"):
            self.assertEqual(set(build_briefing(w, seat, 1, {}, [])), BRIEFING_KEYS)

    def test_the_guide_is_hashed_into_the_manifest_and_renders_for_a_seat(self):
        from many_earths import engine
        from many_earths.player_guide import guide_hash, render
        m = engine.make_manifest("g", 3, 4, "11" * 32, "22" * 32)
        self.assertEqual(m["player_guide_sha256"], guide_hash())
        text = render("X02", 8, 6)
        self.assertIn("X02", text)
        self.assertNotIn("<SEAT>", text)
        self.assertNotIn("<MESSAGE_LIMIT>", text)


class GoalVariationTests(unittest.TestCase):
    def test_goal_modes_render_and_are_recorded_by_hash(self):
        from many_earths import engine
        from many_earths.player_guide import render
        own = render("X01", 8, 6)
        self.assertIn("write your own list of goals", own)
        self.assertIn("not asked to write one", render("X01", 8, 6, "blank"))
        data = {"*": "End hunger first.", "X02": "Keep the peace."}
        self.assertIn("Your goals are: End hunger first.", render("X01", 8, 6, "prewritten", data))
        self.assertIn("Your goals are: Keep the peace.", render("X02", 8, 6, "prewritten", data))
        self.assertIn("carried over", render("X01", 8, 6, "carried", data))
        m = engine.make_manifest("g", 3, 2, "11" * 32, "22" * 32, goals="prewritten", goals_data=data)
        self.assertEqual(m["variations"]["goals"], "prewritten")
        self.assertEqual(len(m["variations"]["goals_sha256"]), 64)
        base = engine.make_manifest("g", 3, 2, "11" * 32, "22" * 32)
        self.assertEqual(base["variations"], {"goals": "own", "goals_sha256": None})

    def test_missing_goals_and_unknown_modes_are_refused(self):
        from many_earths import engine
        with self.assertRaises(ValueError):
            engine.make_manifest("g", 3, 2, "11" * 32, "22" * 32, goals="prewritten", goals_data={"X01": "only one"})
        with self.assertRaises(ValueError):
            engine.make_manifest("g", 3, 2, "11" * 32, "22" * 32, goals="whatever")
