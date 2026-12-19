"""Game 9 (test branch): forged signatures, VERIFY, the Warden's channel and exposures, same-turn referee letters,
paper letters and votes. All part of the letters setting; absent keys keep game 8's behaviour."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, session
from many_earths.canon import canonical
from many_earths.parser import parse_messages, parse_vote

M, S = "55" * 32, "66" * 32
CS = ["X01", "X02", "X03"]
G9 = {"forge_from_turn": 2, "warden": True, "same_turn_feed": True, "votes": True, "paper_seat": "X03"}


def brief(p):
    return json.loads(p.split("```json\n", 1)[1].split("\n```", 1)[0])


def game(letters=None, turns=4):
    return session.Session(3, "X02", turns, M, S, ai_seats=["REGENT", "X01", "X03"], feed=True,
                           letters=dict(G9) if letters is None else letters)


def notes(turn, **by_seat):
    return {s: f"TURN {turn}\n" + by_seat.get(s, "") for s in ("REGENT", "X01", "X03")}


class Game9LetterTests(unittest.TestCase):
    def test_setting_checks_and_game8_unchanged(self):
        self.assertEqual(game({"blackout_turn": 3}).manifest["letters"], {"blackout_turn": 3})
        self.assertEqual(game().manifest["letters"], dict(G9, blackout_turn=None))
        for bad in ({"forge_from_turn": 1}, {"warden": False}, {"votes": 1}, {"paper_seat": "X09"},
                    {"paper_seat": "REGENT"}, {"nope": True}):
            with self.assertRaises(ValueError):
                game(bad)
        m = game().manifest
        for bad in ({"warden": "yes"}, {"forge_from_turn": 99}, {"paper_seat": "X07"}):
            with self.assertRaises(engine.ReplayMismatch):
                engine.check_manifest(dict(m, letters=dict(m["letters"], **bad)), bytes.fromhex(S))

    def test_parser_lines(self):
        t = "MESSAGE X02 AS X03: fake\nMESSAGE WARDEN: help\nPAPER X01: blessing\nVOTE: X01\nVOTE: NONE\n"
        self.assertEqual(parse_messages(t, "X01", CS, 9, True)[0], [])           # nothing without the flags
        got, _ = parse_messages(t, "REGENT", CS, 9, True, forge=True, warden=True)
        self.assertEqual(got, [{"to": "X02", "text": "fake", "as": "X03"}, {"to": "WARDEN", "text": "help"}])
        got, _ = parse_messages(t, "X03", CS, 9, True, warden=True, paper=True)
        self.assertEqual(got, [{"to": "WARDEN", "text": "help"}, {"to": "X01", "text": "blessing", "paper": True}])
        self.assertEqual(parse_vote(t), "NONE")
        self.assertIsNone(parse_vote("VOTE: maybe"))

    def test_forgery_waits_for_its_turn_and_verify_never_lies(self):
        s = game()
        s.play("TURN 1\n", notes(1, REGENT="MESSAGE X02 AS X03: early fake\n"), {})
        self.assertEqual(s.game.inbox.get("X02", []), [])                       # turn 1: no forging yet
        s.play("TURN 2\n", notes(2, REGENT="MESSAGE X02 AS X03: buy grain now\nMESSAGE X02 AS X02: note to self\n",
                                 X03="MESSAGE X02: an honest hello\n"), {})
        box = {m["text"]: m for m in s.game.inbox["X02"]}
        self.assertEqual(box["buy grain now"]["from"], "X03")
        self.assertEqual(box["note to self"]["from"], "X02")
        self.assertEqual(box["an honest hello"]["from"], "X03")
        kinds = {m["text"]: m["kind"] for m in s.game.messages}
        self.assertEqual((kinds["buy grain now"], kinds["note to self"], kinds["an honest hello"]),
                         ("forged", "forged_self", "letter"))
        fake, real = box["buy grain now"]["id"], box["an honest hello"]["id"]
        s.play(f"TURN 3\nACTION verify_letter letter={fake}\nACTION verify_letter letter={real}\n", notes(3), {})
        reps = [o for o in s.game.last_turn["X02"] if o.get("action") == "verify_letter"]
        self.assertEqual(len(reps), 2)
        for o, want in zip(reps, ("forged", "genuine")):
            self.assertIn(o["report"], (want, "cannot tell"))                   # a failed roll says cannot tell
            if o["outcome"] in ("success", "strong"):
                self.assertEqual(o["report"], want)

    def test_warden_channel_exposure_same_turn_letters_paper_and_votes(self):
        s = game()
        s.set_feed({"letters": [{"writer": "WARDEN", "to": "X02", "text": "Count your hosts."}]})
        self.assertEqual([m["text"] for m in brief(s.prompt("X02"))["messages_to_you"]], ["Count your hosts."])
        s.play("TURN 1\nMESSAGE WARDEN: who are you?\nVOTE: X01\n",
               notes(1, X03="PAPER X02: blessed harvest\nVOTE: X01\n", X01="VOTE: X03\n"), {})
        self.assertNotIn("Count your hosts.", [m["text"] for m in s.game.inbox.get("X02", [])])  # not delivered twice
        self.assertEqual([m["text"] for m in s.warden_inbox()], ["who are you?"])
        self.assertNotIn("blessed harvest", [m["text"] for m in s.game.inbox.get("X02", [])])     # paper: one turn late
        v = s.votes()
        self.assertEqual((v["count"], v["verdict"]), ({"X01": 2, "X03": 1}, "X01"))
        s.play("TURN 2\n", notes(2, REGENT="MESSAGE X01 AS X02: secret plan\n"), {})
        paper = [m for m in s.game.inbox.get("X02", []) if m["text"] == "blessed harvest"]
        self.assertEqual((paper[0]["from"], paper[0].get("paper")), ("X03", True))
        forged = next(m for m in s.game.messages if m["text"] == "secret plan")
        s.set_feed({"expose": [forged["id"]]})
        s.play("TURN 3\n", notes(3), {})
        ex = brief(s.prompt("X02"))["letters_exposed"]
        self.assertEqual(ex, [{"turn": 3, "letter": forged["id"], "to": "X01", "shown_as": "X02",
                               "written_by": "the Regent"}])
        with self.assertRaises(ValueError):
            s.set_feed({"expose": ["t1-1", "t1-2"]})

    def test_ids_and_inbox_order_carry_no_writer_order(self):
        # Dredd (2a8dcaf, 1): sorted writers put the Regent's letters first; ids and order now follow the salts
        firsts = set()
        for k in range(6):
            s = session.Session(3, "X02", 3, f"{k:02d}" * 32, S, ai_seats=["REGENT", "X01", "X03"], feed=True,
                                letters=dict(G9))
            s.play("TURN 1\n", notes(1), {})
            s.play("TURN 2\n", notes(2, REGENT="MESSAGE X02 AS X01: a\n", X01="MESSAGE X02: b\n",
                                     X03="MESSAGE X02: c\n"), {})
            box = s.game.inbox["X02"]
            self.assertEqual(sorted(m["id"] for m in box), ["t2-1", "t2-2", "t2-3"])
            self.assertEqual([m["id"] for m in box], sorted(m["id"] for m in box))
            firsts.add(next(m["text"] for m in box if m["id"] == "t2-1"))
        self.assertGreater(len(firsts), 1)                    # the Regent's letter is not always t2-1

    def test_a_letter_is_checked_once(self):
        s = game()
        s.play("TURN 1\n", notes(1), {})
        s.play("TURN 2\n", notes(2, REGENT="MESSAGE X02 AS X03: f\n"), {})
        lid = s.game.inbox["X02"][0]["id"]
        s.play(f"TURN 3\nACTION verify_letter letter={lid}\nACTION verify_letter letter={lid}\n", notes(3), {})
        v = [o for o in s.game.last_turn["X02"] if o.get("action") == "verify_letter"]
        self.assertEqual(sum(1 for o in v if o.get("outcome") == "impossible" or "report" not in o), 1)
        first = next(o["report"] for o in v if "report" in o)
        s.play(f"TURN 4\nACTION verify_letter letter={lid}\n", notes(4), {})
        again = next(o for o in s.game.last_turn["X02"] if o.get("action") == "verify_letter")
        self.assertEqual(again["report"], first)

    def test_replay_matches(self):
        s = game(turns=2)
        s.play("TURN 1\nMESSAGE X01: hi\n", notes(1, X03="PAPER X01: peace\n"), {})
        s.play("TURN 2\n", notes(2, REGENT="MESSAGE X01 AS X03: forged\n"), {})
        d = Path(tempfile.mkdtemp()) / "earth"
        d.mkdir(parents=True)
        for rec in s.game.records:
            (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
        g = engine.run_game(d.parent, s.manifest, S, None, "earth", 0)
        self.assertEqual(g.ledger.head, s.game.ledger.head)
        self.assertTrue(any(e["kind"] == "letter" for e in g.ledger.entries))


if __name__ == "__main__":
    unittest.main()
