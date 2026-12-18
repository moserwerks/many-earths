"""Test rules: a deal that is not mirrored stays open as an offer for one turn."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, session
from many_earths.validator import match_deals
from many_earths.rules_load import load_rules
from many_earths.seats import ScriptedSeat

M, S = "77" * 32, "88" * 32
MENU = load_rules()["menu"]
OFFER = "ACTION trade_deal partner=X02 gives=oil gets=grain\n"
ACCEPT = "ACTION trade_deal partner=X01 gives=grain gets=oil\n"


def deals(rec):
    return sorted((r["seat"], r["slot"]) for r in rec["rulings"] if r["action"] == "trade_deal")


class OfferTests(unittest.TestCase):
    def game(self):
        return session.Session(4, "X01", 4, M, S, ai_seats=["X02"])

    def test_offer_then_accept_next_turn(self):
        s = self.game()
        s.play(OFFER, {"X02": ""})
        self.assertEqual(deals(s.game.records[-1]), [])
        self.assertIn("open as an offer", s.game.last_turn["X01"][0]["why"])
        s.play("", {"X02": ACCEPT})
        rec = s.game.records[-1]
        self.assertEqual(deals(rec), [("X01", 1000), ("X02", 0)])      # both sides happen this turn
        self.assertTrue(any(e["event"] == "offer_accepted" for e in rec["events"]))
        self.assertIn("offer accepted", [x["outcome"] for x in s.game.last_turn["X01"]])

    def test_offer_lasts_one_turn(self):
        s = self.game()
        s.play(OFFER, {"X02": ""})
        s.play("", {"X02": ""})
        s.play("", {"X02": ACCEPT})
        self.assertEqual(deals(s.game.records[-1]), [])

    def test_wrong_mirror_does_not_accept(self):
        s = self.game()
        s.play(OFFER, {"X02": ""})
        s.play("", {"X02": "ACTION trade_deal partner=X01 gives=gold gets=oil\n"})
        self.assertEqual(deals(s.game.records[-1]), [])

    def test_an_offer_is_accepted_once(self):
        offers = [{"seat": "X01", "slot": 0, "action": "trade_deal", "partner": "X02",
                   "params": {"partner": "X02", "gives": "oil", "gets": "grain"}}]
        a = {"slot": 0, "action": "trade_deal", "params": {"partner": "X01", "gives": "grain", "gets": "oil"},
             "target": "X01", "occ": 0}
        b = dict(a, slot=1)
        out, void, acc = match_deals({"X01": [], "X02": [a, b]}, MENU, offers)
        self.assertEqual(len(acc), 1)
        self.assertEqual(len(void), 1)
        self.assertEqual(len(out["X01"]), 1)

    def test_same_turn_mirror_still_works(self):
        s = self.game()
        s.play(OFFER, {"X02": ACCEPT})
        self.assertEqual(deals(s.game.records[-1]), [("X01", 0), ("X02", 0)])

    def test_control_earth_sees_the_same_offer(self):
        s = self.game()
        s.play(OFFER, {"X02": ""})
        s.play("", {"X02": ACCEPT})
        self.assertEqual(deals(s.control.records[-1]), [("X01", 1000), ("X02", 0)])


    def test_accepted_offer_has_its_own_roll_key(self):       # Dredd T1
        s = self.game()
        s.play(OFFER, {"X02": ""})
        fresh = "ACTION trade_deal partner=X02 gives=gold gets=food\n"      # a second, new deal with X02
        s.play(fresh, {"X02": ACCEPT + "ACTION trade_deal partner=X01 gives=food gets=gold\n"})
        occ = sorted((r["slot"], r["occurrence"]) for r in s.game.records[-1]["rulings"]
                     if r["seat"] == "X01" and r["action"] == "trade_deal")
        self.assertEqual(len(occ), 2)
        self.assertNotEqual(occ[0][1], occ[1][1])

    def test_partner_is_told_of_the_offer(self):
        s = self.game()
        s.play(OFFER, {"X02": ""})
        offers = s.offers_to("X02")
        self.assertEqual(offers[0]["from"], "X01")
        self.assertEqual(offers[0]["to_accept_write"], ACCEPT.strip())
        self.assertIn("open_offers_to_you", s.prompt("X02"))
        self.assertEqual(s.offers_to("X01"), [])


class OfferSeat(ScriptedSeat):
    def note(self, turn, briefing):
        if self.seat_id == "X01" and turn == 1:
            return "TURN 1\n" + OFFER
        if self.seat_id == "X02" and turn == 2:
            return "TURN 2\n" + ACCEPT
        return f"TURN {turn}\n"


class OfferReplayTests(unittest.TestCase):
    def test_replay_rebuilds_offers_from_the_notes(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        m = engine.make_manifest("o", 3, 3, M, S, regent=False)
        d = tmp / "g"
        engine.write_manifest(d, m)

        def factory(manifest, rules):
            master = bytes.fromhex(manifest["master_seed_hex"])
            return lambda seat: OfferSeat(seat, master, rules["menu"])
        g = engine.run_game(d, m, S, factory, "earth")
        rec = json.loads((d / "earth" / "turn_002.json").read_text())
        self.assertEqual(deals(rec), [("X01", 1000), ("X02", 0)])
        g2 = engine.run_game(d, m, S, None, "earth")
        self.assertEqual(g2.game_head, g.game_head)
        # recorded events must follow from the notes (Dredd Q2)
        p = d / "earth" / "turn_001.json"
        rec1 = json.loads(p.read_text())
        rec1["events"] = [e for e in rec1["events"] if e["event"] != "void_deal"]
        p.write_text(json.dumps(rec1, sort_keys=True, separators=(",", ":")) + "\n")
        with self.assertRaises(engine.ReplayMismatch):
            engine.run_game(d, m, S, None, "earth")


if __name__ == "__main__":
    unittest.main()
