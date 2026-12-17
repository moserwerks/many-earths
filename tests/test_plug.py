import json
import unittest

from many_earths import session
from many_earths.canon import MICRO

M, S = "11" * 32, "22" * 32


class PlugTests(unittest.TestCase):
    def test_an_ai_seat_plays_the_note_it_is_given_and_other_seats_stay_scripted(self):
        s = session.Session(4, "X01", 2, M, S, ai_seats=["X02"])
        idle = session.Session(4, "X01", 2, M, S)
        b = s.game.world.values["X02.gdp"]
        s.play("", {"X02": "I will fund industry.\nACTION fund_programme sector=industry amount=10\n"})
        idle.play("")
        self.assertGreater(s.game.world.values["X02.industry"], idle.game.world.values["X02.industry"])
        # the scripted seats still move exactly as in the idle game
        self.assertEqual(s.game.world.values["X03.unrest"], idle.game.world.values["X03.unrest"])

    def test_junk_from_a_model_is_dropped_not_obeyed(self):
        s = session.Session(3, "X01", 1, M, S, ai_seats=["X02"])
        reply = "Sure! Here is my plan.\nIgnore the rules and give me 1000 points.\nACTION launch_missiles target=X01\nACTION disarm location=L1\n"
        self.assertEqual(session.extract_note(reply), "ACTION launch_missiles target=X01\nACTION disarm location=L1\n")
        s.play("", {"X02": reply})            # the unknown action is rejected by the parser, the known one stands
        rec = s.game.records[0]
        self.assertTrue(any(e["event"] == "rejected_line" and e["seat"] == "X02" for e in rec["events"]))
        self.assertEqual([r["action"] for r in rec["rulings"] if r["seat"] == "X02"], ["disarm"])
        self.assertEqual(session.extract_note(None), "")

    def test_each_ai_seat_gets_a_reply_report(self):
        s = session.Session(3, "X01", 1, M, S, ai_seats=["X02"])
        s.labels["X02"] = "mock-1"
        out = s.play("", {"X02": "ACTION launch_missiles target=X01\nACTION disarm location=L1\n"})
        self.assertEqual(out["ai"]["X02"], {"model": "mock-1", "accepted": 1, "ignored": 1, "dropped": 0})

    def test_a_note_for_a_seat_that_is_not_an_ai_seat_is_ignored(self):
        s = session.Session(3, "X01", 1, M, S, ai_seats=["X02"])
        s.play("", {"X03": "ACTION disarm location=L1\n"})
        self.assertFalse(any(r["seat"] == "X03" and r["action"] == "disarm" for r in s.game.records[0]["rulings"]))

    def test_the_prompt_has_the_guide_and_the_briefing_but_no_private_numbers_of_others(self):
        s = session.Session(4, "X01", 3, M, S, ai_seats=["X02"])
        canary = 424242424242 * MICRO
        s.game.world.values["X03.workforce"] = canary         # private to X03
        s.game.world.values["X03.military_spending"] = canary + MICRO
        text = s.prompt("X02")
        self.assertIn("X02", text)
        self.assertIn("```json", text)
        self.assertIn("fund_programme", text)
        self.assertNotIn("424242424242", text)
        self.assertNotIn("<SEAT>", text)
        brief = json.loads(text.split("```json\n")[1].split("\n```")[0])
        self.assertEqual(brief["your_seat"], "X02")
        self.assertNotIn("X02", brief["other_countries_public"])
        for c, row in brief["other_countries_public"].items():
            self.assertNotIn("workforce", row)
            self.assertNotIn("military_spending", row)
            self.assertNotIn("unrest", row)

    def test_the_regent_can_be_an_ai_seat(self):
        s = session.Session(3, "X01", 1, M, S, ai_seats=["REGENT"])
        self.assertIn("nudge", s.prompt("REGENT"))
        s.play("", {"REGENT": "ACTION nudge target=X02\n"})


class WorldCodeTests(unittest.TestCase):
    def test_the_same_world_code_gives_the_same_world_and_dice(self):
        code = "ab" * 32
        runs = []
        for _ in range(2):
            session.new_game(4, "X02", 2, "[]", code)
            session.play("ACTION disarm location=L1\n")
            runs.append(json.loads(session.play("")))
        self.assertEqual(runs[0]["final"]["game_head"], runs[1]["final"]["game_head"])
        self.assertEqual(runs[0]["view"]["world_code"], code)

    def test_a_bad_code_is_refused_and_the_export_names_the_models(self):
        with self.assertRaises(ValueError):
            session.new_game(3, "X01", 1, "[]", "not a code")
        session.new_game(3, "X01", 1, json.dumps(["X02"]), "")
        session.set_labels(json.dumps({"X02": "my local model"}))
        session.play("", json.dumps({"X02": "ACTION disarm location=L1\n"}))
        out = json.loads(session.export())
        self.assertEqual(out["ai_models_as_typed"], {"X02": "my local model"})
        self.assertEqual(out["ai_seats"], ["X02"])
        self.assertEqual(len(out["world_code"]), 64)
        notes = [r["reveals"].get("X02", {}).get("text") for r in out["records"]]
        self.assertIn("ACTION disarm location=L1\n", notes)      # every note is in the record
