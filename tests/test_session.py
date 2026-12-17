import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, session

M, S = "11" * 32, "22" * 32


class SessionTests(unittest.TestCase):
    def test_a_session_plays_the_same_game_as_the_engine(self):
        """The web session is not a second engine: with the scripted note it matches run_game on both Earths."""
        s = session.Session(5, "X02", 4, M, S)
        for _ in range(4):
            s.play(s.suggest())
        m = engine.make_manifest("web", 5, 4, M, S)
        tmp = Path(tempfile.mkdtemp())
        g = engine.run_game(tmp / "a", m, S, engine.default_seat_factory, "earth", 0)
        c = engine.run_game(tmp / "b", engine.control_manifest(m), S, engine.default_seat_factory, "control", 0)
        self.assertEqual(s.game.ledger.head, g.ledger.head)
        self.assertEqual(s.control.ledger.head, c.ledger.head)

    def test_playing_as_the_regent_and_as_a_country(self):
        for seat in ("REGENT", "X01"):
            s = session.Session(3, seat, 2, M, S)
            self.assertTrue(all(m["name"] == "nudge" for m in s.menu()) == (seat == "REGENT"))
            r = s.play("")                                  # an empty note is a legal pass
            self.assertEqual(r["mine"], [])
            s.play(s.suggest())
            self.assertTrue(s.view()["done"])
            self.assertEqual(len(s.final()["rows"]), 3)

    def test_check_previews_cost_rejects_and_drops(self):
        s = session.Session(3, "X01", 2, M, S)
        note = "ACTION military_operation target=X02\nACTION military_operation target=X03\nACTION military_operation target=X02\nnonsense"
        c = s.check(note)
        self.assertEqual(c["rejects"][0]["line"], 4)
        self.assertEqual(c["spent"]["military"], 15)
        self.assertTrue(c["dropped"])                        # more than the military points allow

    def test_my_rolls_are_the_engines_rolls(self):
        s = session.Session(3, "X01", 1, M, S)
        r = s.play("ACTION impose_sanctions target=X02\nACTION send_aid target=X03")
        sanc = next(m for m in r["mine"] if m["action"] == "impose_sanctions")
        self.assertEqual(sanc["dice"], "3d6")
        self.assertEqual(len(sanc["rolled"]), 1)
        self.assertIn(sanc["outcome"], ("strong", "success", "partial", "failure"))

    def test_the_game_cannot_run_past_its_last_turn(self):
        s = session.Session(3, "X01", 1, M, S)
        s.play("")
        with self.assertRaises(ValueError):
            s.play("")

    def test_json_wrappers(self):
        out = json.loads(session.new_game(4, "X03", 2))
        self.assertEqual(out["view"]["seat"], "X03")
        r = json.loads(session.play(session.suggest()))
        self.assertEqual(r["view"]["turn"], 2)
        self.assertIn("manifest", json.loads(session.export()))
