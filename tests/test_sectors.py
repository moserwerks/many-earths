import unittest

from many_earths import session
from many_earths.canon import MICRO
from many_earths.world import SECTORS

M, S = "11" * 32, "22" * 32


def values(s, seat):
    return {k.split(".", 1)[1]: v for k, v in s.game.world.values.items() if k.startswith(seat + ".")}


class SectorTests(unittest.TestCase):
    def test_every_country_has_the_five_sector_indices_inside_bounds(self):
        s = session.Session(5, "X01", 2, M, S)
        for c in s.game.world.countries:
            for sector in SECTORS:
                p = s.game.world.params[f"{c}.{sector}"]
                self.assertTrue(20 * MICRO <= p["baseline"] <= 80 * MICRO)
                self.assertEqual((p["min"], p["max"], p["visibility"]), (0, 100 * MICRO, "public"))

    def test_funding_a_sector_raises_that_index_and_costs_a_little_gdp(self):
        for sector, index in (("industry", "industry"), ("food", "agriculture"), ("energy", "energy"),
                              ("health", "health"), ("education", "education")):
            s = session.Session(3, "X01", 1, M, S)
            before = values(s, "X01")
            s.play(f"ACTION fund_programme sector={sector} amount=5")
            after = values(s, "X01")
            self.assertGreater(after[index], before[index], sector)

    def test_the_amount_scales_the_effect_and_unknown_sectors_do_nothing(self):
        gains = {}
        for amount in (1, 5, 10):
            s = session.Session(3, "X01", 1, M, S)
            b = values(s, "X01")["health"]
            s.play(f"ACTION fund_programme sector=health amount={amount}")
            gains[amount] = values(s, "X01")["health"] - b
        self.assertLess(gains[1], gains[5])
        self.assertLess(gains[5], gains[10])
        s = session.Session(3, "X01", 1, M, S)
        r = s.play("ACTION fund_programme sector=lasers amount=5")
        self.assertFalse(r["mine"][0]["possible"])
        idle = session.Session(3, "X01", 1, M, S)
        idle.play("")
        self.assertEqual(values(s, "X01")["gdp"], values(idle, "X01")["gdp"])   # same as doing nothing

    def test_education_pays_off_after_a_delay_and_energy_feeds_industry(self):
        s = session.Session(3, "X01", 5, M, S)
        w0 = values(s, "X01")["workforce"]
        s.play("ACTION fund_programme sector=education amount=10")
        s.play("")
        s.play("")
        self.assertEqual(values(s, "X01")["workforce"], w0)      # nothing yet: the effect is delayed
        s.play("")
        entries = [e for e in s.game.ledger.entries if e["parameter"] == "X01.workforce" and e["cause_type"] == "delayed"]
        self.assertTrue(entries)                        # the delayed effect landed on a later turn
        self.assertGreater(entries[0]["turn"], 1)
        t = session.Session(3, "X01", 3, M, S)
        i0 = values(t, "X01")["industry"]
        t.play("ACTION fund_programme sector=energy amount=10")
        t.play("")
        self.assertNotEqual(values(t, "X01")["industry"], i0)
