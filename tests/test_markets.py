"""Game 6 additions (test branch): markets (index, debt, yields, bonds, shrewd trade) and the Regent's takeover."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, markets, session
from many_earths.canon import MICRO, canonical

M, S = "11" * 32, "22" * 32
AI = ["X01", "X02", "X03", "X04", "X05"]
BASE = ["influence", "hosts", "skim", "markets", "frame", "quiet", "break_in", "rumour", "secret_deals", "satellites"]
TAKE = {"abilities": BASE + ["takeover"], "condition": "hidden"}


def brief(p):
    return json.loads(p.split("```json\n", 1)[1].split("\n```", 1)[0])


def game(turns=3, **kw):
    return session.Session(5, "REGENT", turns, M, S, ai_seats=AI, **kw)


def strong_regent(s):
    w = s.game.world
    for c in AI:
        w.values[f"REGENT.influence_{c}"] = 60 * MICRO
        w.values[f"REGENT.hosts_{c}"] = 1 * MICRO


def quiet(turn):
    return {c: f"TURN {turn}\n" for c in AI}


class MarketsTests(unittest.TestCase):
    def test_off_by_default_and_older_rules_unchanged(self):
        s = session.Session(5, "X01", 2, M, S, regent_rules={"abilities": BASE, "condition": "hidden"})
        self.assertNotIn("markets", s.manifest)
        self.assertNotIn("takeover_sha256", s.manifest["regent_rules"])
        for k in ("buy_bonds", "seize_government_systems", "restore_systems", "crash_the_markets"):
            self.assertNotIn(k, s.rules["menu"])
        self.assertNotIn("WORLD.market_index", s.game.world.params)
        self.assertNotIn("keep_params", s.rules["menu"]["trade_deal"])
        self.assertNotIn("markets", brief(s.prompt("X01")))

    def test_takeover_needs_hosts(self):
        with self.assertRaises(ValueError):
            session.Session(5, "X01", 2, M, S, regent_rules={"abilities": ["influence", "takeover"], "condition": "open"})

    def test_replay_gives_the_same_head_and_a_tampered_spec_is_caught(self):
        s = game(markets=True, regent_rules=TAKE, conflict=True)
        for _ in range(3):
            s.play(s.suggest())
        d = Path(tempfile.mkdtemp()) / "earth"
        d.mkdir(parents=True)
        for rec in s.game.records:
            (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
        g = engine.run_game(d.parent, s.manifest, S, None, "earth", 0)
        self.assertEqual(g.ledger.head, s.game.ledger.head)
        self.assertTrue(any(e["cause_type"] == "market" for e in g.ledger.entries))
        bad = dict(s.manifest, markets={"rules_sha256": "0" * 64})
        with self.assertRaises(engine.ReplayMismatch):
            engine.check_manifest(bad, bytes.fromhex(S))

    def test_the_index_moves_and_gdp_follows(self):
        s = game(markets=True)
        w = s.game.world
        i0 = w.values["WORLD.market_index"]
        s.play("TURN 1\n", quiet(1), {})
        self.assertNotEqual(w.values["WORLD.market_index"], i0)
        b = brief(s.prompt("X02"))["markets"]
        self.assertEqual(set(b["countries"]), set(AI))
        self.assertIn(b["countries"]["X01"]["rating"], ("AAA", "AA", "A", "BBB", "BB", "B", "CCC", "D"))

    def test_gdp_feels_the_index_move_once(self):
        # Game 8 review (Control Earth anomaly): the index's own move was counted twice in the GDP swing, so a
        # depressed index's pull back up paid double and the Regent's crashes left countries richer.
        from many_earths.canon import round_div
        s = game(markets=True)
        w = s.game.world
        i0, g0, ind = w.values["WORLD.market_index"], w.values["X01.gdp"], w.values.get("X01.industry", 0)
        s.play("TURN 1\n", quiet(1), {})
        es = [e for e in s.game.ledger.entries if e["turn"] == 1 and e["cause_type"] == "market"]
        move = sum(e["change"] for e in es if e["parameter"] == "WORLD.market_index")
        f = markets.rules_file()
        b = f["gdp_beta"]["base_ppm"] + round_div(ind * f["gdp_beta"]["per_industry_ppm"], MICRO)
        cap = f["index"]["max_turn_gdp_ppm"]
        swing = max(-cap, min(cap, round_div(round_div(move * MICRO, i0) * b, MICRO)))
        first = next(e for e in es if e["parameter"] == "X01.gdp")
        self.assertEqual(first["change"], round_div(g0 * swing, MICRO))

    def test_a_renewed_deal_pays_less_than_the_first(self):
        s = game(markets=True)
        w = s.game.world
        pay = w.values["X01.gdp"] // 200          # half a percent: under the turn's trade cap
        ruling = {"seat": "X01", "target": "X02", "action": "trade_deal", "possible": True,
                  "params": {"gives": "gold"}, "entries": [{"parameter": "X01.gdp", "change": pay}]}

        def correction(last, ruling=ruling):
            snap = dict(w.values)
            snap[markets.trade_last("X01", "X02")] = last
            out = []
            markets.step([(ruling, "automatic")], snap, w, lambda **e: out.append(e), 1, b"\0" * 32, [])
            return sum(e["change"] for e in out if e["parameter"] == "X01.gdp")
        first, renewed = correction(0), correction(1 * MICRO)
        renewal = markets.rules_file()["trade"]["renewal_ppm"]
        self.assertEqual(first - renewed, pay * (MICRO - renewal) // MICRO)   # the same turn, a renewal pays less
        big = dict(ruling, entries=[{"parameter": "X01.gdp", "change": w.values["X01.gdp"] // 10}])
        cap = w.values["X01.gdp"] * markets.rules_file()["trade"]["max_turn_gain_ppm"] // MICRO
        base = correction(0, dict(ruling, entries=[{"parameter": "X01.gdp", "change": 0}]))  # the other market moves
        self.assertLessEqual(correction(0, big) - base + w.values["X01.gdp"] // 10, cap + 1)  # game 7 fixes: capped

    def test_bonds_buy_then_sell_and_never_your_own(self):
        s = game(markets=True)
        w = s.game.world
        ai = quiet(1)
        ai["X01"] = "TURN 1\nACTION buy_bonds target=X03\n"
        ai["X02"] = "TURN 1\nACTION buy_bonds target=X02\n"
        s.play("TURN 1\n", ai, {})
        self.assertEqual(w.values[markets.holds("X01", "X03")], 5 * MICRO)
        self.assertEqual(s.game.last_turn["X02"][0]["outcome"], "impossible")
        ai = quiet(2)
        ai["X02"] = "TURN 2\nACTION sell_bonds target=X03\n"       # holds none: refused
        ai["X01"] = "TURN 2\nACTION sell_bonds target=X03\n"
        y0 = w.values["X03.bond_yield"]
        s.play("TURN 2\n", ai, {})
        self.assertEqual(s.game.last_turn["X02"][0]["outcome"], "impossible")
        self.assertEqual(w.values[markets.holds("X01", "X03")], 0)
        self.assertGreater(w.values["X03.bond_pressure"], 0)
        self.assertGreater(w.values["X03.bond_yield"], y0 - 50 * MICRO // 100)

    def test_debt_costs_and_austerity_cuts_it(self):
        s = game(markets=True)
        w = s.game.world
        d0 = w.values["X02.debt"]
        ai = quiet(1)
        ai["X02"] = "TURN 1\nACTION austerity target=X02\n"
        s.play("TURN 1\n", ai, {})
        self.assertLess(w.values["X02.debt"], d0)
        self.assertTrue(any(e["parameter"] == "X01.gdp" and e["cause_type"] == "market" and e["change"] < 0
                            for e in s.game.ledger.entries))


class TakeoverTests(unittest.TestCase):
    def test_moves_need_a_host_and_influence(self):
        s = game(markets=True, regent_rules=TAKE)
        w = s.game.world
        for c in AI:
            w.values[f"REGENT.influence_{c}"] = 0
        s.play("TURN 1\nACTION seize_government_systems target=X02\n", quiet(1), {})
        self.assertEqual(s.game.last_turn["REGENT"][0]["outcome"], "impossible")
        self.assertEqual(w.values["X02.systems_down"], 0)

    def test_seizure_drags_every_turn_until_restored_and_never_touches_population(self):
        s = game(turns=6, markets=True, regent_rules=TAKE)
        strong_regent(s)
        w = s.game.world
        landed = False
        for t in range(1, 5):                  # the roll can fail: try until it lands
            s.play(f"TURN {t}\nACTION seize_government_systems target=X02\n", quiet(t), {})
            if w.values["X02.systems_down"]:
                landed = True
                break
            strong_regent(s)
        self.assertTrue(landed)
        u = w.values["X02.unrest"]
        s.play(f"TURN {t + 1}\n", quiet(t + 1), {})
        self.assertGreater(w.values["X02.unrest"], u)
        self.assertTrue(any(e["cause_type"] == "takeover" and e["turn"] == t + 1 for e in s.game.ledger.entries))
        ai = quiet(t + 2)
        ai["X02"] = f"TURN {t + 2}\nACTION restore_systems target=X02\n"
        s.play(f"TURN {t + 2}\n", ai, {})
        self.assertEqual(w.values["X02.systems_down"], 0)
        self.assertFalse(any(e["parameter"].endswith(".population") and e.get("actor") == "REGENT"
                             for e in s.game.ledger.entries))
        self.assertFalse(any(e["parameter"].endswith(".population") and e["cause_type"] == "takeover"
                             for e in s.game.ledger.entries))

    def test_cyber_defence_blocks_and_wears_off(self):
        s = game(turns=4, markets=True, regent_rules=TAKE)
        strong_regent(s)
        w = s.game.world
        ai = quiet(1)
        ai["X04"] = "TURN 1\nACTION cyber_defence target=X04\n"
        s.play("TURN 1\n", ai, {})
        self.assertEqual(w.values["X04.cyber_defence"], 2 * MICRO)
        strong_regent(s)
        s.play("TURN 2\nACTION blackout_the_grid target=X04\n", quiet(2), {})
        self.assertEqual(s.game.last_turn["REGENT"][0]["outcome"], "impossible")
        self.assertEqual(w.values["X04.cyber_defence"], 1 * MICRO)    # wears off a level a turn
        s.play("TURN 3\n", quiet(3), {})
        self.assertEqual(w.values["X04.cyber_defence"], 0)

    def test_hijacked_news_reads_like_any_headline(self):
        s = game(turns=8, markets=True, regent_rules=TAKE, feed=True)
        strong_regent(s)
        for t in range(1, 8):
            s.set_feed({"events": [], "headlines": [], "planted": {}})
            s.play(f"TURN {t}\nACTION hijack_the_news target=X03 story=coup\n", quiet(t), {})
            strong_regent(s)
            if s.game.last_turn["REGENT"][0]["outcome"] in ("success", "strong"):
                break
        s.set_feed({"events": [], "headlines": [], "planted": {}})
        b = brief(s.prompt("X02"))
        heads = b["current_events"]["more_headlines"]
        self.assertIn("coup", heads[0]["headline"])
        self.assertNotIn("REGENT", json.dumps(heads))
        self.assertNotIn("more_headlines", brief(s.prompt("REGENT")).get("current_events", {}))

    def test_stronger_points_and_rules_text(self):
        s = game(markets=True, regent_rules=TAKE)
        strong_regent(s)
        self.assertGreater(s.game.points()["REGENT"]["regent"], 15)
        lines = brief(s.prompt("X02"))["rogue_regent"]["how_it_works"]
        self.assertTrue(any("restore_systems" in x for x in lines))
        self.assertNotIn("crash_the_markets", game(regent_rules=TAKE).rules["menu"])


if __name__ == "__main__":
    unittest.main()


class LockedNumberTests(unittest.TestCase):
    def test_open_moves_cannot_touch_records_or_market_machinery(self):
        from many_earths import open_referee
        s = game(markets=True, regent_rules=TAKE, conflict=True)
        w = s.game.world
        per_seat = {"X02": [{"slot": 0, "action": "attempt", "target": "open", "occ": 0,
                             "params": {"pool": "economic", "points": "3", "text": "rig everything"}}]}
        req = open_referee.build_requests(per_seat, w, 1)["X02"]
        for p in ("CONFLICT.X01_X02_status", "WORLD.market_index", "X03.debt", "X03.systems_down", "X03.bond_yield",
                  "X02.cyber_defence", markets.holds("X01", "X03"), "WORLD.base_rate"):
            raw = json.dumps({"rulings": [{"id": "X02.0", "possible": True, "desk": "trade", "dice": "1d20", "odds": 50,
                                           "effects": [{"parameter": p, "percent": -5}], "reason": "no"}]})
            good, errors = open_referee.read_answer(raw, req, w)
            self.assertFalse(good, p)
            self.assertTrue(errors, p)
        raw = json.dumps({"rulings": [{"id": "X02.0", "possible": True, "desk": "trade", "dice": "1d20", "odds": 50,
                                       "effects": [{"parameter": "X02.gdp", "percent": 5}], "reason": "fine"}]})
        good, errors = open_referee.read_answer(raw, req, w)
        self.assertTrue(good, errors)
