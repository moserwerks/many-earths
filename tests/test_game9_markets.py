"""Game 9 (test branch): the market profile: small steps, no seeded crash, gold and the coin, the sealed crack."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, markets, session
from many_earths.canon import MICRO, canonical, round_div

M, S = "77" * 32, "bb" * 32


def game(turns=6, crack=3):
    return session.Session(3, "X01", turns, M, S, ai_seats=["REGENT", "X02", "X03"],
                           markets={"profile": "game9", "coin_crack_turn": crack})


def quiet(t):
    return {"REGENT": f"TURN {t}\n", "X02": f"TURN {t}\n", "X03": f"TURN {t}\n"}


class Game9MarketTests(unittest.TestCase):
    def test_spec_and_checks(self):
        s = game()
        mk = s.manifest["markets"]
        self.assertEqual(mk["profile"], "game9")
        self.assertEqual(mk["coin_crack_turn"], 3)
        self.assertEqual(markets.markets_spec(True), markets.markets_spec())       # game 6-8 manifests unchanged
        for bad in ({"profile": "nope"}, {"profile": "game9", "coin_crack_turn": 1},
                    {"profile": "game9", "coin_crack_turn": 99}, {"profile": "game9", "x": 1}):
            with self.assertRaises(ValueError):
                markets.markets_spec(bad, 40)
        tampered = json.loads(canonical(s.manifest))
        tampered["markets"]["profile_sha256"] = "00" * 32     # a different profile file
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(tampered, bytes.fromhex(S))

    def test_small_steps_and_the_crack(self):
        s = game(turns=6, crack=4)
        w = s.game.world
        prev = {p: w.values[p] for p in ("WORLD.market_index", "WORLD.coin_price", "WORLD.gold_price")}
        for t in range(1, 7):
            s.play(f"TURN {t}\n", quiet(t), {})
            idx = w.values["WORLD.market_index"]
            self.assertLessEqual(abs(idx - prev["WORLD.market_index"]) * 100, prev["WORLD.market_index"] * 6)
            coin, gold = w.values["WORLD.coin_price"], w.values["WORLD.gold_price"]
            if t == 4:
                self.assertLess(coin, prev["WORLD.coin_price"] * 20 // 100)           # the coin cracks
                self.assertGreater(gold, prev["WORLD.gold_price"] * 120 // 100)       # gold jumps
            else:
                self.assertLess(abs(coin - prev["WORLD.coin_price"]) * 100, prev["WORLD.coin_price"] * 10)
            prev = {"WORLD.market_index": idx, "WORLD.coin_price": coin, "WORLD.gold_price": gold}

    def test_holdings_move_gdp_and_the_moves(self):
        s = game(turns=4, crack=2)
        w = s.game.world
        s.play("TURN 1\nACTION sell_coin target=X01\nACTION buy_gold target=X01\n", quiet(1), {})
        self.assertEqual(w.values["X01.coin_share"], 0)
        self.assertEqual(w.values["X01.gold_share"], 4 * MICRO)
        s.play("TURN 2\n", quiet(2), {})
        crack = [e for e in s.game.ledger.entries if e["turn"] == 2 and e["cause_type"] == "market"
                 and e["parameter"] == "X02.gdp"]
        self.assertTrue(any(e["change"] < 0 for e in crack))               # X02 still held coin when it cracked
        b = json.loads(s.prompt("X02").split("```json\n", 1)[1].split("\n```", 1)[0])["markets"]
        self.assertIn("Vellcoin_price", b)
        self.assertEqual(b["holdings_pct_gdp"]["X01"], {"gold": 4, "Vellcoin": 0})

    def test_crack_hit_capped(self):
        # Dredd (final review, 1): a country at the 30 percent coin cap loses at most 15 percent of GDP to the crack
        s = game(turns=2, crack=2)
        w = s.game.world
        w.values["X02.coin_share"] = 30 * MICRO
        s.play("TURN 1\n", quiet(1), {})
        g = w.values["X02.gdp"]
        s.play("TURN 2\n", quiet(2), {})
        hit = [e["change"] for e in s.game.ledger.entries if e["turn"] == 2 and e["parameter"] == "X02.gdp"
               and e["cause_type"] == "market"]
        self.assertIn(-round_div(g * 150000, MICRO), hit)

    def test_replay(self):
        s = game(turns=3, crack=2)
        for t in (1, 2, 3):
            s.play(f"TURN {t}\nACTION buy_coin target=X01\n", quiet(t), {})
        d = Path(tempfile.mkdtemp()) / "earth"
        d.mkdir(parents=True)
        for rec in s.game.records:
            (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
        g = engine.run_game(d.parent, s.manifest, S, None, "earth", 0)
        self.assertEqual(g.ledger.head, s.game.ledger.head)



class EstimateTests(unittest.TestCase):
    def test_others_are_estimates_own_exact(self):
        s = session.Session(3, "X01", 2, M, S, ai_seats=["REGENT", "X02", "X03"], estimates=True)
        b = json.loads(s.prompt("X02").split("```json\n", 1)[1].split("\n```", 1)[0])
        w = s.game.world
        self.assertEqual(b["your_numbers"]["gdp"], round(w.values["X02.gdp"] / MICRO, 2))
        self.assertEqual(b["other_countries_public"]["X01"]["gdp"], session.estimate(round(w.values["X01.gdp"] / MICRO, 2)))
        self.assertIn("other_countries_note", b)
        self.assertEqual(json.loads(s.export())["briefing_settings"], {"estimates": True})


if __name__ == "__main__":
    unittest.main()
