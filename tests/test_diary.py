"""Goals and diaries (test branch, Dredd plan 6, 6b, 6c): six ranked goals, diary memory, the viewer record."""
import json
import unittest

from many_earths import engine, session
from many_earths.commits import check_reveal
from many_earths.diary import entry_from, goals_from

M, S = "11" * 32, "22" * 32
SIX = "".join(f"# GOAL {i}: secret goal {i} of X01\n" for i in range(1, 7))


def brief(p):
    return json.loads(p.split("```json\n", 1)[1].split("\n```", 1)[0])


class ParseTests(unittest.TestCase):
    def test_six_five_and_none(self):
        self.assertEqual(len(goals_from(SIX)), 6)
        self.assertEqual(len(goals_from("".join(SIX.splitlines(True)[:5]))), 5)
        self.assertEqual(goals_from("ACTION fund_programme sector=health\n"), {})

    def test_a_goal_line_holding_an_action_is_only_text(self):
        s = session.Session(3, "X01", 1, M, S)
        c = s.check("# GOAL 1: ACTION blockade target=X02\n")
        self.assertEqual(c["ok"], 0)
        self.assertEqual(goals_from("# GOAL 1: ACTION blockade target=X02")[1], "ACTION blockade target=X02")

    def test_entry_is_capped(self):
        lines = entry_from("# a\n# b\n# c\n# d\n# " + "x" * 900)
        self.assertEqual(lines, ["a", "b", "c"])
        self.assertLessEqual(len(entry_from("# " + "y" * 900)[0]), 300)


class SessionTests(unittest.TestCase):
    def test_base_unchanged_when_off(self):
        self.assertNotIn("diary_memory", engine.make_manifest("g", 3, 2, M, S))
        s = session.Session(3, "X01", 2, M, S)
        s.play(SIX + s.suggest())
        b = brief(s.prompt("X01"))
        self.assertNotIn("your_goals", b)
        self.assertNotIn("your_last_diary", b)
        self.assertIsNone(s.view()["diary_panel"])

    def test_own_goals_and_diary_come_back_and_nobody_else_sees_them(self):
        s = session.Session(3, "X01", 3, M, S, ai_seats=["X02"], diary_memory="goals_and_last")
        s.goals_round({"X01": SIX, "X02": "# GOAL 1: rival plan\n"})
        b = brief(s.prompt("X01"))
        self.assertEqual(b["your_goals"][0]["goal"], "secret goal 1 of X01")
        note = "# diary of X01 turn one\nACTION fund_programme sector=health\n"
        s.play(note, {"X02": "# diary of X02\nACTION fund_programme sector=health\n"})
        b = brief(s.prompt("X01"))
        self.assertEqual(b["your_last_diary"], [{"turn": 1, "lines": ["diary of X01 turn one"]}])
        for seat in s.manifest["seats"]:
            if seat == "X01":
                continue
            p = s.prompt(seat)
            self.assertNotIn("secret goal", p)
            self.assertNotIn("diary of X01", p)
        note2 = "# diary of X01 again\nATTEMPT economic 1: a festival\n"
        ai = {"X02": "# diary of X02\nATTEMPT economic 1: build a port\n"}
        seats = s.referee_seats(note2, ai)
        self.assertEqual(seats, ["X01", "X02"])
        for seat in seats:
            rp = s.referee_prompt(note2, ai, [], seat)
            self.assertNotIn("diary of", rp)
            self.assertNotIn("secret goal", rp)

    def test_goals_round_once_and_before_turn_one(self):
        s = session.Session(3, "X01", 2, M, S)
        s.goals_round({"X01": SIX})
        with self.assertRaises(ValueError):
            s.goals_round({"X01": SIX})
        t = session.Session(3, "X01", 2, M, S)
        t.play(t.suggest())
        with self.assertRaises(ValueError):
            t.goals_round({"X01": SIX})

    def test_live_view_refused_with_a_human_seat(self):
        with self.assertRaises(ValueError):
            session.Session(3, "X01", 2, M, S, diary_view="live")
        session.Session(3, "X01", 2, M, S, diary_view="live", human_seat=False)

    def test_viewer_record_matches_the_sealed_texts(self):
        s = session.Session(3, "X01", 2, M, S, diary_view="after_game")
        s.goals_round({"X01": SIX})
        self.assertIsNone(s.view()["diary_panel"])
        s.play("# <script>alert(1)</script> ACTION blockade target=X02\n" + s.suggest())
        s.play(s.suggest())
        rows = s.view()["diary_panel"]
        self.assertEqual(rows[0]["turn"], 0)
        self.assertTrue(check_reveal(s.round0["X01"]["text"], s.round0["X01"]["salt"], rows[0]["commitment"]))
        for rec in s.game.records:
            for seat, r in rec["reveals"].items():
                self.assertTrue(check_reveal(r["text"], r["salt"], rec["commitments"][seat]))
        mine = [r for r in rows if r["seat"] == "X01" and r["turn"] == 1][0]
        self.assertEqual(mine["diary"], ["<script>alert(1)</script> ACTION blockade target=X02"])
        e = json.loads(s.export())
        self.assertEqual(e["goals_and_diaries"], rows)
        self.assertEqual(e["goals"]["X01"]["goals_written"], "6 of 6")
        self.assertIn("not proof of its reasoning", e["goals_and_diaries_note"])


if __name__ == "__main__":
    unittest.main()
