import unittest

from many_earths import dice, seeds
from many_earths.rules_load import load_rules

S = seeds.Seeds(bytes.fromhex("11" * 32), bytes.fromhex("22" * 32))


def roll(spec="1d100", adv="none", turn=1, seat="X01", action="blockade", target="X02", occ=0):
    return dice.roll_raw(S.dice, turn, seat, action, target, occ, spec, adv)


class DiceTests(unittest.TestCase):
    def test_specs(self):
        self.assertEqual(dice.parse_spec("3d6"), (3, 6))
        for bad in ("d6", "0d6", "5d6", "1d7", "1d1000", "x", "1d", "2d-6"):
            with self.assertRaises(ValueError):
                dice.parse_spec(bad)

    def test_rolls_stay_in_range_and_are_repeatable(self):
        for spec, (lo, hi) in {"1d100": (1, 100), "3d6": (3, 18), "2d10": (2, 20), "1d4": (1, 4)}.items():
            for t in range(1, 60):
                kept, rolled = roll(spec, turn=t)
                self.assertTrue(lo <= kept <= hi)
                self.assertEqual((kept, rolled), roll(spec, turn=t))

    def test_golden_rolls(self):
        self.assertEqual(roll("1d100")[0], 11)
        self.assertEqual(roll("3d6")[0], GOLDEN_3D6)

    def test_key_is_the_action_not_amount_or_order(self):
        self.assertEqual(roll(), roll())
        self.assertNotEqual({roll(occ=k)[0] for k in range(8)}, {roll()[0]})

    def test_exact_distributions(self):
        self.assertEqual(sum(c for _, c in dice.distribution(3, 6)), 216)
        self.assertEqual(dict(dice.distribution(3, 6))[10], 27)
        self.assertEqual(dict(dice.distribution(2, 6))[7], 6)

    def test_3d6_at_least_10_is_62_5_percent(self):
        # 135 of 216; no naturals on multiple dice, so the ppm is exact (rounded down)
        self.assertEqual(dice.odds_ppm("3d6", 10, 0, "none"), 625000)

    def test_d20_with_a_natural_20_and_natural_1(self):
        # dc 11: totals 11..19 succeed, 20 is a critical (also success), 1 is a fumble (failure, below dc anyway)
        self.assertEqual(dice.odds_ppm("1d20", 11, 0, "none"), 500000)
        # dc 2: totals 2..20 succeed, but a natural 1 fails: 19 of 20
        self.assertEqual(dice.odds_ppm("1d20", 2, 0, "none"), 950000)
        # a natural 20 beats any dc
        self.assertEqual(dice.classify(20, "1d20", 99, 0), "strong")
        self.assertEqual(dice.classify(1, "1d20", 1, 20), "failure")

    def test_d100_naturals_are_96_to_100_and_1_to_5(self):
        self.assertEqual(dice.classify(96, "1d100", 101, 0), "strong")
        self.assertEqual(dice.classify(5, "1d100", 1, 0), "failure")
        self.assertEqual(dice.classify(30, "1d100", 1, 0), "success")
        self.assertEqual(dice.crit_faces(1, 6), 0)                    # small dice have no naturals

    def test_bands(self):
        self.assertEqual(dice.classify(50, "1d100", 50, 0), "success")
        self.assertEqual(dice.classify(91, "1d100", 50, 0), "strong")      # top fifth of a 51% chance
        self.assertEqual(dice.classify(70, "1d100", 50, 0), "success")
        self.assertEqual(dice.classify(45, "1d100", 50, 0), "partial")     # near miss
        self.assertEqual(dice.classify(30, "1d100", 50, 0), "failure")
        self.assertEqual(dice.classify(45, "1d100", 50, 5), "success")     # modifier lowers what is needed

    def test_strong_results_are_a_minority(self):
        for spec, dc in (("1d100", 46), ("1d20", 5), ("3d6", 8), ("2d10", 6)):
            n, s = dice.parse_spec(spec)
            whole = s ** n
            strong = sum(c for t, c in dice.distribution(n, s) if dice.classify(t, spec, dc, 0) == "strong")
            self.assertLess(strong / whole, 0.30, (spec, dc))

    def test_modifier_swings_a_bell_curve_more_than_a_flat_die(self):
        base3, plus3 = dice.odds_percent("3d6", 11, 0, "none"), dice.odds_percent("3d6", 11, 3, "none")
        base100, plus3_100 = dice.odds_percent("1d100", 51, 0, "none"), dice.odds_percent("1d100", 51, 3, "none")
        self.assertGreater(plus3 - base3, plus3_100 - base100)

    def test_advantage_and_disadvantage(self):
        flat = dice.odds_percent("1d20", 11, 0, "none")
        adv = dice.odds_percent("1d20", 11, 0, "advantage")
        dis = dice.odds_percent("1d20", 11, 0, "disadvantage")
        self.assertTrue(dis < flat < adv, (dis, flat, adv))
        kept, rolled = roll("1d20", "advantage")
        self.assertEqual((len(rolled), kept), (2, max(rolled)))
        kept, rolled = roll("1d20", "disadvantage")
        self.assertEqual(kept, min(rolled))

    def test_published_odds_match_the_rolls(self):
        cases = [("1d100", 41, 0, "none"), ("3d6", 11, 0, "none"), ("1d20", 11, 2, "advantage"),
                 ("2d10", 9, -1, "disadvantage"), ("1d6", 4, 0, "none")]
        for spec, dc, mod, adv in cases:
            n = 6000
            wins = sum(dice.classify(roll(spec, adv, turn=1 + i % 37, seat=f"X{i % 97:03d}", occ=i // 97)[0],
                                     spec, dc, mod) in ("strong", "success") for i in range(n))
            want = dice.odds_ppm(spec, dc, mod, adv) / 1_000_000
            self.assertAlmostEqual(wins / n, want, delta=0.03, msg=f"{spec} dc {dc} mod {mod} {adv}")

    def test_bell_curve_is_centred_flat_die_is_not(self):
        three = [roll("3d6", turn=1 + i % 37, seat=f"X{i % 97:03d}", occ=i // 97)[0] for i in range(4000)]
        mid = sum(9 <= v <= 12 for v in three) / len(three)
        self.assertGreater(mid, 0.45)     # exact is 0.4861 for 9..12
        flat = [roll("1d12", turn=1 + i % 37, seat=f"X{i % 97:03d}", occ=i // 97)[0] for i in range(4000)]
        self.assertAlmostEqual(sum(v <= 6 for v in flat) / len(flat), 0.5, delta=0.04)

    def test_choose_dc_hits_the_target_odds(self):
        self.assertEqual(dice.odds_percent("1d100", dice.choose_dc("1d100", 55), 0, "none"), 55)
        self.assertEqual(dice.odds_percent("1d100", dice.choose_dc("1d100", 99), 0, "none"), 95)  # fumbles cap it
        self.assertAlmostEqual(dice.odds_percent("3d6", dice.choose_dc("3d6", 60), 0, "none"), 60, delta=6)

    def test_every_menu_dice_spec_is_allowed(self):
        for name, a in load_rules()["menu"].items():
            dice.parse_spec(a.get("dice", "1d100"))


GOLDEN_3D6 = 7

if __name__ == "__main__":
    unittest.main()
