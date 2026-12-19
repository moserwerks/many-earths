"""Game 8 (test branch): unsigned letters for anyone, the blackout, referee letters, signed pairs, a depression start."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, session
from many_earths.canon import MICRO, canonical
from many_earths.parser import parse_messages

M, S = "33" * 32, "44" * 32
CS = ["X01", "X02", "X03"]


def brief(p):
    return json.loads(p.split("```json\n", 1)[1].split("\n```", 1)[0])


def game(**kw):
    return session.Session(3, "REGENT", 4, M, S, feed=True, **kw)


class LetterTests(unittest.TestCase):
    def test_parser_needs_the_setting_for_unsigned(self):
        line = "MESSAGE UNSIGNED X02: the harbour is mined\n"
        self.assertEqual(parse_messages(line, "X01", CS, 6)[0], [])                       # base: refused
        msgs, rej = parse_messages(line, "X01", CS, 6, allow_unsigned=True)
        self.assertEqual(msgs, [{"to": "X02", "text": "the harbour is mined", "unsigned": True}])
        self.assertEqual(parse_messages("MESSAGE X02: hi\n", "X01", CS, 6, True)[0], [{"to": "X02", "text": "hi"}])

    def test_off_by_default(self):
        s = session.Session(3, "X01", 2, M, S)
        self.assertNotIn("letters", s.manifest)
        self.assertNotIn("start", s.manifest)
        self.assertNotIn("letters", brief(s.prompt("X02")))

    def test_setting_checks(self):
        for bad in ({"blackout_turn": 1}, {"blackout_turn": 9}, {"blackout_turn": True}, {"other": 1}):
            with self.assertRaises(ValueError):
                game(letters=bad)
        with self.assertRaises(ValueError):
            session.Session(3, "X01", 2, M, S, start="depression")                       # needs markets
        self.assertEqual(game(letters={}).manifest["letters"], {"blackout_turn": None})
        m = game(letters={"blackout_turn": 3}).manifest                                 # Dredd F1: replay refuses edits
        for bad in ({"letters": 5}, {"letters": {"blackout_turn": "x"}}, {"letters": {"blackout_turn": 1}},
                    {"start": "boom"}, {"start": "depression"}):
            with self.assertRaises(engine.ReplayMismatch):
                engine.check_manifest(dict(m, **bad), S)

    def log(self, rec, s):
        return engine.message_log(rec, s.game.world.countries, 6, s.manifest.get("letters"))

    def test_unsigned_blackout_and_signed_pairs(self):
        s = game(letters={"blackout_turn": 3})
        rec = {"turn": 2, "reveals": {}, "commitments": {}}
        from many_earths.commits import commit
        for seat, text in (("X01", "MESSAGE X02: signed hello\nMESSAGE UNSIGNED X03: a quiet warning\n"),
                           ("X02", "MESSAGE X01: back to you\n")):
            rec["reveals"][seat] = {"text": text, "salt": "ab" * 32}
            rec["commitments"][seat] = commit(text, bytes.fromhex("ab" * 32))
        got = {(m["writer"], m["to"]): m["shown"] for m in self.log(rec, s)}
        self.assertEqual(got, {("X01", "X02"): "X01", ("X01", "X03"): "unsigned", ("X02", "X01"): "X02"})
        rec["turn"] = 3                                                               # the blackout
        got = {(m["writer"], m["to"]): m["shown"] for m in self.log(rec, s)}
        self.assertEqual(set(got.values()), {"unsigned"})
        rec["feed"] = {"signed_pairs": [["X02", "X01"]]}                              # a restored channel
        got = {(m["writer"], m["to"]): m["shown"] for m in self.log(rec, s)}
        self.assertEqual(got[("X01", "X02")], "X01")
        self.assertEqual(got[("X01", "X03")], "unsigned")
        self.assertEqual(got[("X02", "X01")], "X02")

    def test_referee_letters_arrive_unsigned_and_the_record_keeps_the_writer(self):
        s = game(letters={"blackout_turn": 3})
        s.set_feed({"letters": [{"writer": "TIP", "to": "X02", "text": "A crash is coming."},
                                {"writer": "WARDEN", "to": "X03", "text": "Check the letter about grain."}],
                    "signed_pairs": [["X01", "X03"]]})
        for bad in ({"letters": [{"writer": "X01", "to": "X02", "text": "x"}]},
                    {"letters": [{"writer": "TIP", "to": "X09", "text": "x"}]},
                    {"letters": [{"writer": "TIP", "to": "X02", "text": ""}]},
                    {"signed_pairs": [["X01", "X01"]]}):
            with self.assertRaises(ValueError):
                s.set_feed(bad)
        with self.assertRaises(ValueError):
            game().set_feed({"letters": []})                                         # only with the setting
        s.set_feed({"letters": [{"writer": "TIP", "to": "X02", "text": "A crash is coming."}]})
        for _ in range(4):
            s.play(s.suggest())
        self.assertIn({"from": "unsigned", "sent_turn": 1, "text": "A crash is coming."},
                      [m for m in s.game.inbox.get("X02", [])] or
                      [m for r in [s.game.records[0]] for m in engine.deliver_messages(
                          r, s.game.world.countries, 6, s.manifest["letters"]).get("X02", [])])
        self.assertIn({"turn": 1, "from": "TIP", "to": "X02", "text": "A crash is coming.", "shown_as": "unsigned"},
                      s.game.messages)
        d = Path(tempfile.mkdtemp()) / "earth"
        d.mkdir(parents=True)
        for rec in s.game.records:
            (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
        self.assertEqual(engine.run_game(d.parent, s.manifest, S, None, "earth", 0).ledger.head, s.game.ledger.head)

    def test_the_briefing_explains_letters_but_never_the_blackout(self):
        s = game(letters={"blackout_turn": 3})
        b = brief(s.prompt("X02"))
        self.assertIn("MESSAGE UNSIGNED", b["letters"])
        self.assertNotIn("blackout", json.dumps(b).lower())


class DepressionTests(unittest.TestCase):
    def test_everyone_starts_deep_by_the_same_share(self):
        base = session.Session(3, "X01", 2, M, S, markets=True, world="worldbank")
        dep = session.Session(3, "X01", 2, M, S, markets=True, world="worldbank", start="depression")
        a, b = base.game.world.values, dep.game.world.values
        for c in CS:
            self.assertAlmostEqual(b[f"{c}.gdp"] / a[f"{c}.gdp"], 0.8, places=5)
            self.assertEqual(b[f"{c}.debt"] - a[f"{c}.debt"], 25 * MICRO)
            self.assertGreater(b[f"{c}.bond_yield"], a[f"{c}.bond_yield"])
            self.assertEqual(dep.game.world.params[f"{c}.gdp"]["baseline"], a[f"{c}.gdp"])   # recovered = baseline
        self.assertEqual(b["WORLD.market_index"], 55 * MICRO)
        self.assertEqual(dep.manifest["start"], "depression")


if __name__ == "__main__":
    unittest.main()
