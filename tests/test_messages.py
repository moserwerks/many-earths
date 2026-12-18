"""Seat-to-seat messages: sealed in the note, delivered next turn to the recipient only."""
import json
import unittest

from many_earths import session
from many_earths.engine import REGENT
from many_earths.parser import MESSAGE_MAX_CHARS, parse_messages

M, S = "55" * 32, "66" * 32
C = ["X01", "X02", "X03", "X04"]


class ParseTests(unittest.TestCase):
    def test_limit_length_and_recipient(self):
        note = "\n".join([f"MESSAGE X02: hello {i}" for i in range(8)] +
                         ["MESSAGE X09: nobody", "MESSAGE X01: myself", "MESSAGE X03 no colon",
                          "MESSAGE X03: " + "a" * (MESSAGE_MAX_CHARS + 1)])
        msgs, rej = parse_messages(note, "X01", C, 6)
        self.assertEqual(len(msgs), 6)
        self.assertEqual(len(rej), 6)          # 2 over the limit, bad country, self, no colon, too long

    def test_message_lines_are_not_rejected_as_actions(self):
        s = session.Session(4, "X01", 2, M, S)
        c = s.check("MESSAGE X02: hi\nACTION fund_programme sector=health amount=10\n")
        self.assertEqual(c["ok"], 1)
        self.assertEqual(c["rejects"], [])
        self.assertEqual(c["messages"], [{"to": "X02", "text": "hi"}])


class DeliveryTests(unittest.TestCase):
    def test_long_message_line_is_not_rejected_as_a_long_action(self):
        s = session.Session(4, "X01", 2, M, S)
        long_msg = "MESSAGE X02: " + "b" * 250       # over the 200-char action line limit, under the message limit
        c = s.check(long_msg + "\n")
        self.assertEqual(c["rejects"], [])
        self.assertEqual(len(c["messages"]), 1)

    def test_delivered_next_turn_to_recipient_only_and_same_on_control(self):
        s = session.Session(4, "X01", 3, M, S, ai_seats=["X03"])
        s.play("MESSAGE X02: Sign the mirror deal and we lower tariffs.\n",
               {"X03": "MESSAGE X04: Our border is quiet.\nACTION fund_programme sector=health amount=10\n"})
        self.assertEqual(s.game.inbox["X02"], [{"from": "X01", "sent_turn": 1,
                                                "text": "Sign the mirror deal and we lower tariffs."}])
        self.assertEqual(s.game.inbox["X04"][0]["from"], "X03")
        self.assertNotIn("X01", s.game.inbox)
        self.assertEqual(s.control.inbox, s.game.inbox)
        # only the recipient's prompt carries it
        self.assertIn("Our border is quiet.", s.prompt("X04"))
        self.assertNotIn("Our border is quiet.", s.prompt("X02"))
        self.assertNotIn("Sign the mirror deal", s.prompt("X04"))
        s.play("")
        self.assertEqual(s.game.inbox, {})      # nothing carries over
        x = json.loads(s.export())
        self.assertEqual([(m["turn"], m["from"], m["to"]) for m in x["messages"]],
                         [(1, "X01", "X02"), (1, "X03", "X04")])

    def test_regent_messages_arrive_unsigned_and_not_on_control(self):
        s = session.Session(4, REGENT, 2, M, S)
        s.play("MESSAGE X02: Someone at this table is counting your soldiers.\n")
        self.assertEqual(s.game.inbox["X02"][0]["from"], "unsigned")
        self.assertEqual(s.control.inbox, {})
        x = json.loads(s.export())
        self.assertEqual(x["messages"][0]["from"], REGENT)   # published after the game with its sender

    def test_messages_are_covered_by_the_note_commitment(self):
        s = session.Session(4, "X01", 1, M, S)
        s.play("MESSAGE X02: hello\n")
        rec = s.game.records[0]
        self.assertIn("MESSAGE X02: hello", rec["reveals"]["X01"]["text"])
        self.assertIn("X01", rec["commitments"])

    def test_ai_reply_keeps_message_lines(self):
        self.assertIn("MESSAGE X02: hi", session.extract_note("Sure!\nMESSAGE X02: hi\nACTION x\nblah"))


if __name__ == "__main__":
    unittest.main()


class FeedbackTests(unittest.TestCase):
    """Players are told about lines that did not count, and are shown the allowed values."""

    def test_void_deal_is_reported_back_next_turn(self):
        s = session.Session(4, "X01", 2, M, S)
        s.play("ACTION trade_deal partner=X02 gives=oil gets=food\nACTION fund_programme sector=farming amount=5\n")
        last = s.game.last_turn["X01"]
        void = [o for o in last if o["outcome"] == "void"]
        self.assertEqual(len(void), 1)
        self.assertEqual(void[0]["partner"], "X02")
        self.assertIn("void", json.dumps(json.loads(s.prompt("X01").split("```json\n")[1].split("\n```")[0])
                                      ["your_moves_last_turn"]))

    def test_prompt_lists_choices_for_every_parameter(self):
        s = session.Session(4, "X01", 2, M, S)
        brief = json.loads(s.prompt("X01").split("```json\n")[1].split("\n```")[0])
        for m in brief["your_menu"]:
            for p in m["params"]:
                self.assertIn(p, m["choices"], (m["action"], p))
        fund = next(m for m in brief["your_menu"] if m["action"] == "fund_programme")
        self.assertIn("food", fund["choices"]["sector"])
        self.assertNotIn("agriculture", fund["choices"]["sector"])
        trade = next(m for m in brief["your_menu"] if m["action"] == "trade_deal")
        self.assertIn("word for word", trade["choices"]["note"])
