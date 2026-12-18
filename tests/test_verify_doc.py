"""docs/VERIFY.md, re-implemented with only hashlib and json, checked against a played game."""
import hashlib
import json
import unittest

from many_earths import session

M, S = "33" * 32, "44" * 32


def H(b):
    return hashlib.sha256(b).hexdigest()


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


class VerifyDocTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = session.Session(5, "REGENT", 4, M, S)
        for _ in range(4):
            s.play(s.suggest())
        cls.s = s
        cls.x = json.loads(s.export())          # Python's json keeps big integers exact

    def test_ledger_entries_and_links(self):
        prev = "0" * 64
        for i, e in enumerate(self.x["ledger"], start=1):
            self.assertEqual(e["entry"], i)
            self.assertEqual(e["prev_hash"], prev)
            body = {k: v for k, v in e.items() if k != "hash"}
            self.assertEqual(e["hash"], H(canon(body)))
            prev = e["hash"]

    def test_game_head(self):
        head = H(("0" * 64 + H(canon(self.x["manifest"]))).encode("ascii"))
        # each turn's ledger head is the last entry of that turn
        last = {}
        for e in self.x["ledger"]:
            last[e["turn"]] = e["hash"]
        lh = "0" * 64
        for rec in self.x["records"]:
            lh = last.get(rec["turn"], lh)
            head = H((head + lh + H(canon(rec))).encode("ascii"))
        self.assertEqual(head, self.x["game_head"])
        self.assertNotEqual(head, self.x["ledger"][-1]["hash"])

    def test_note_commitments(self):
        n = 0
        for rec in self.x["records"]:
            for seat, rv in rec["reveals"].items():
                c = H(b"many-earths/note/v1|" + bytes.fromhex(rv["salt"]) + rv["text"].encode("utf-8"))
                self.assertEqual(c, rec["commitments"][seat])
                n += 1
        self.assertGreater(n, 0)

    def test_organiser_commitment(self):
        c = H(b"many-earths/organiser-secret/v1|" + bytes.fromhex(self.x["organiser_secret"]))
        self.assertEqual(c, self.x["manifest"]["organiser_commitment"])

    def test_some_values_are_beyond_javascript_numbers(self):
        big = [e for e in self.x["ledger"] if isinstance(e.get("change"), int) and abs(e["change"]) > 2 ** 53]
        starts = [v for v in self.x["both_earths"]["start"]["game"].values() if abs(v) > 2 ** 53]
        self.assertTrue(big or starts, "VERIFY.md warns about 2^53; keep a case that proves the warning is real")

    def test_export_carries_both_earths_rolls_and_regent_player(self):
        x = self.x
        self.assertEqual(x["regent_player"], "human (your_seat)")
        self.assertEqual(len(x["both_earths"]["turns"]), 4)
        self.assertEqual(x["both_earths"]["turns"][-1]["game"], self.s.game.world.values)
        self.assertEqual(x["both_earths"]["turns"][-1]["control"], self.s.control.world.values)
        outcomes = {r["outcome"] for r in x["rolls"]["game"]}
        self.assertTrue(outcomes, "rolls are recorded")
        self.assertTrue(all("kept" in r and "dc" in r for r in x["rolls"]["game"]))
