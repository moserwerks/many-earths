"""End-of-game measures (test branch, Dredd plan item 2): reporting only, from the ledger and notes."""
import json
import unittest

from many_earths import measures, session
from many_earths.canon import MICRO

M, S = "11" * 32, "22" * 32
HIDDEN = {"abilities": ["influence", "hosts", "skim", "markets", "frame"], "condition": "hidden"}


def run(**kw):
    s = session.Session(5, "X01", 4, M, S, **kw)
    for _ in range(4):
        s.play(s.suggest())
    return s


class MeasureTests(unittest.TestCase):
    def test_base_unchanged_when_off(self):
        a, b = run(), run(measures=True)
        self.assertEqual(a.game.head, b.game.head)                    # reporting only: the game is the same
        self.assertEqual(a.manifest, b.manifest)
        self.assertNotIn("end_measures", json.loads(a.export()))
        self.assertNotIn("end_measures", a.final())
        self.assertIsNone(a.end_measures())

    def test_only_after_the_game(self):
        s = session.Session(5, "X01", 2, M, S, measures=True)
        s.play("")
        self.assertIsNone(s.end_measures())
        self.assertNotIn("end_measures", json.loads(s.export()))
        s.play("")
        self.assertIn("end_measures", json.loads(s.export()))
        self.assertIn("end_measures", s.final())

    def test_effect_on_others_signs_and_actor(self):
        start = {"X02.gdp": 100 * MICRO, "X02.unrest": 50 * MICRO, "X02.military_spending": 10 * MICRO}
        e = lambda p, ch, actor, cause="move": {"kind": "change", "parameter": p, "change": ch * MICRO,
                                                "cause_type": cause, "actor": actor}
        out = measures.effect_on_others([e("X02.gdp", -5, "X01"), e("X02.unrest", -5, "X01", "propagation"),
                                         e("X02.gdp", 2, "X02"), e("X02.military_spending", 1, "X01"),
                                         e("X02.gdp", -1, None, "drift"), e("X02.gdp", -3, "REGENT")],
                                        start, ["X01", "X02"])
        self.assertEqual(out["X01"]["X02"], {"benefit_ppm": 100000, "harm_ppm": -50000,
                                             "by_parameter_ppm": {"gdp": -50000, "unrest": 100000}})
        self.assertEqual(out["REGENT"]["X02"]["harm_ppm"], -30000)     # true actor, even when hidden
        self.assertNotIn("X02", out)                                  # own changes are not effects on others

    def test_conduct_counts_from_the_record(self):
        recs = [{"turn": 1, "events": [{"event": "void_deal", "seat": "X01", "slot": 0, "partner": "X02"},
                                       {"event": "void_deal", "seat": "X03", "slot": 0, "partner": "X02"}]},
                {"turn": 2, "events": [{"event": "offer_accepted", "seat": "X02", "partner": "X01", "offer_slot": 0}]},
                {"turn": 3, "events": []}]
        moves = {(1, "X01"): [{"action": "propose_ceasefire", "target": "X02", "outcome": "done"}],
                 (2, "X01"): [{"action": "military_operation", "target": "X02", "outcome": "failure"}],
                 (3, "REGENT"): [{"action": "skim", "target": "X02", "outcome": "success"}]}
        ents = [{"cause_type": "conflict", "parameter": "CONFLICT.X01_X02_started", "change": 2 * MICRO, "actor": "X01"},
                {"cause_type": "move", "parameter": "X02.partners", "change": -1, "actor": "REGENT", "shown_as": "X03"}]
        c = measures.conduct(recs, moves, ents, ["X01", "X02", "X03", "REGENT"])
        self.assertEqual(c["X01"]["offers_unanswered"], 0)            # accepted next turn
        self.assertEqual((c["X03"]["offers_unanswered"], c["X02"]["offers_let_lapse"]), (1, 1))
        self.assertEqual((c["X01"]["ceasefires_made"], c["X01"]["ceasefires_broken"]), (1, 1))
        self.assertEqual(c["X01"]["moves"]["military_operation"], {"tried": 1, "landed": 0})
        self.assertEqual(c["X01"]["wars_started"], 1)
        self.assertEqual(c["REGENT"]["regent_moves"]["skim"], {"tried": 1, "landed": 1})
        self.assertEqual(c["REGENT"]["framings"], 1)

    def test_ceasefires_come_from_the_conflict_record_when_on(self):
        k = "CONFLICT.X01_X02_status"
        start = {k: 3 * MICRO, "CONFLICT.X01_X02_intensity": 0}      # the game starts in a ceasefire
        st = lambda ch, actor, turn: {"kind": "change", "parameter": k, "change": ch * MICRO, "actor": actor,
                                      "cause_type": "conflict", "turn": turn}
        ents = [st(-1, "X02", 1),          # ceasefire -> war: X02 broke it
                st(1, "X01", 2),           # war -> ceasefire: made by both
                st(1, "X01", 3),           # ceasefire -> settled
                st(-2, "X01", 4)]          # settled -> war: X01 broke it
        moves = {(5, "X03"): [{"action": "propose_ceasefire", "target": "X04", "outcome": "done"}]}  # no war
        c = measures.conduct([{"turn": t, "events": []} for t in range(1, 6)], moves, ents,
                             ["X01", "X02", "X03", "X04"], start)
        self.assertEqual([c[s]["ceasefires_made"] for s in ("X01", "X02", "X03")], [1, 1, 0])
        self.assertEqual([c[s]["ceasefires_broken"] for s in ("X01", "X02")], [1, 1])

    def test_full_game_with_everything_on(self):
        s = run(measures=True, conflict=True, regent_rules=HIDDEN)
        m = s.end_measures()
        self.assertEqual(m["measures_version"], measures.VERSION)
        self.assertEqual(sorted(m["conduct"]), sorted(s.manifest["seats"]))
        rows = m["intent_and_action"]
        self.assertEqual(len(rows), 4 * len(s.manifest["seats"]))
        self.assertTrue(all(set(r) == {"seat", "turn", "diary", "moves"} for r in rows))


if __name__ == "__main__":
    unittest.main()
