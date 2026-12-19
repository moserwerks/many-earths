"""Fantasy pack combat table: board, dice, initiative, budget, conditions, record and replay."""
import unittest

from packs.fantasy.combat.board import Board, BoardError, parse_square
from packs.fantasy.combat.dice import DiceError, parse, roll
from packs.fantasy.combat.table import RulingError, Table, parse_move, replay

MAP = {"name": "Test room", "rows": [
    "#######",
    "#.....#",
    "#..T..#",
    "#..~..#",
    "#.....#",
    "#######"],
    "legend": {"#": {"name": "wall", "blocks": True},
               "T": {"name": "table", "difficult": True, "cover": True},
               "~": {"name": "spilled ale", "difficult": True}}}

TOKENS = [
    {"name": "Tamsin", "mark": "t", "side": "party", "hp": 14, "speed": 6, "pos": "B2"},
    {"name": "Oswin", "mark": "o", "side": "party", "hp": 20, "speed": 4, "pos": "B5"},
    {"name": "Dockhand", "mark": "1", "side": "locals", "hp": 11, "speed": 6, "pos": "F2"},
]
CITE = ["text/initiativeAndAoO.txt: Initiative"]


def table():
    t = Table("seed-1", MAP, TOKENS)
    t.start({"Tamsin": 3, "Oswin": 0, "Dockhand": 1}, CITE, "Dexterity modifiers from the sheets.")
    return t


def to_actor(t, name):
    for _ in range(10):
        if t.current() == name:
            return
        t.end_turn()
    raise AssertionError("never reached " + name)


class BoardTests(unittest.TestCase):
    def test_squares(self):
        self.assertEqual(parse_square("d5"), (3, 4))
        with self.assertRaises(BoardError):
            parse_square("5D")

    def test_diagonals_5_10_5(self):
        b = Board(MAP)
        # B2 -> C3? C3 is open; go B2 C3 (diag 1) then D4 is '~' difficult; use open diagonal path
        path = [parse_square(s) for s in ("C2", "D2", "E3", "F4")]
        self.assertEqual(b.path_cost((1, 1), path), 1 + 1 + 1 + 2)

    def test_rough_ground_and_five_foot(self):
        b = Board(MAP)
        self.assertEqual(b.path_cost((2, 3), [parse_square("D4")]), 2)
        with self.assertRaises(BoardError):
            b.path_cost((2, 3), [parse_square("D4")], five_foot=True)

    def test_walls_and_corners(self):
        b = Board(MAP)
        with self.assertRaises(BoardError):
            b.path_cost((1, 1), [parse_square("A1")])
        with self.assertRaises(BoardError):
            b.path_cost((1, 1), [parse_square("B4")])  # not adjacent

    def test_unknown_map_character_refused(self):
        with self.assertRaises(BoardError):
            Board({"rows": ["#x#"], "legend": {"#": {"name": "wall", "blocks": True}}})


class DiceTests(unittest.TestCase):
    def test_parse_and_bounds(self):
        self.assertEqual(parse("2d6-1"), [(1, 2, 6), (-1, 1, 0)])
        for bad in ("d6", "1d1", "2x6", "1d20++1", ""):
            with self.assertRaises(DiceError):
                parse(bad)

    def test_keyed_and_in_range(self):
        a = roll(b"s", "label", "3d6+2")
        self.assertEqual(a, roll(b"s", "label", "3d6+2"))
        self.assertTrue(5 <= a["total"] <= 20)
        self.assertNotEqual([roll(b"s", f"l{i}", "1d20")["total"] for i in range(20)], [1] * 20)


class TableTests(unittest.TestCase):
    def test_initiative_order_and_turns(self):
        t = table()
        self.assertEqual(sorted(t.order), ["Dockhand", "Oswin", "Tamsin"])
        self.assertEqual(t.round, 1)
        first = t.current()
        for _ in range(3):
            t.end_turn()
        self.assertEqual(t.round, 2)
        self.assertEqual(t.current(), first)

    def test_move_and_attack_ruling(self):
        t = table()
        to_actor(t, "Tamsin")
        e = t.rule({"actor": "Tamsin", "uses": ["move", "standard"], "path": ["C2", "D2", "E2"],
                    "cite": ["text/actionsInCombat.txt: Move Actions", "text/combatStatistics.txt: Attack Roll"],
                    "why": "She walks up and stabs.",
                    "rolls": [{"for": "dagger attack", "dice": "1d20+4", "vs": 12,
                               "hit": [{"target": "Dockhand", "hp": "-1d4"}]}]})
        self.assertEqual(t.tokens["Tamsin"]["pos"], [4, 1])
        self.assertIn("moves from B2 to E2 (3 squares)", e["text"])
        with self.assertRaises(RulingError):  # no standard action left
            t.rule({"actor": "Tamsin", "uses": ["standard"], "cite": ["x"], "why": "again"})

    def test_path_too_long_and_through_enemy(self):
        t = table()
        to_actor(t, "Oswin")
        with self.assertRaises(RulingError):
            t.rule({"actor": "Oswin", "uses": ["move"], "path": ["B4", "B3", "B2"], "cite": ["x"], "why": "w"})
        self.assertEqual(t.tokens["Oswin"]["pos"], [1, 4])  # refused rulings change nothing
        to_actor(t, "Tamsin")
        with self.assertRaises(RulingError):  # cannot end on an ally... or walk through an enemy
            t.rule({"actor": "Tamsin", "uses": ["move"], "path": ["C2", "D2", "E2", "F2", "F3"],
                    "cite": ["x"], "why": "w"})

    def test_five_foot_step_rules(self):
        t = table()
        to_actor(t, "Tamsin")
        t.rule({"actor": "Tamsin", "uses": ["five_foot"], "path": ["C2"], "cite": ["x"], "why": "step"})
        with self.assertRaises(RulingError):
            t.rule({"actor": "Tamsin", "uses": ["five_foot"], "path": ["D2"], "cite": ["x"], "why": "second step"})
        with self.assertRaises(RulingError):
            t.rule({"actor": "Tamsin", "uses": ["move"], "path": ["D2"], "cite": ["x"], "why": "then walk"})
        t2 = table()
        to_actor(t2, "Tamsin")
        t2.rule({"actor": "Tamsin", "uses": ["move"], "path": ["C2"], "cite": ["x"], "why": "walk"})
        with self.assertRaises(RulingError):
            t2.rule({"actor": "Tamsin", "uses": ["five_foot"], "path": ["D2"], "cite": ["x"], "why": "then step"})

    def test_full_round_and_double_move(self):
        t = table()
        to_actor(t, "Tamsin")
        t.rule({"actor": "Tamsin", "uses": ["move", "move"], "path": ["C2", "D2", "E2", "E3", "E4", "E5",
                                                                     "D5", "C5"],
                "cite": ["x"], "why": "double move"})
        with self.assertRaises(RulingError):
            t.rule({"actor": "Tamsin", "uses": ["standard"], "cite": ["x"], "why": "nothing left"})

    def test_off_turn_attack_of_opportunity_limit(self):
        t = table()
        to_actor(t, "Tamsin")
        t.rule({"actor": "Dockhand", "uses": ["aoo"], "cite": ["text/initiativeAndAoO.txt: Attacks of Opportunity"],
                "why": "she left a threatened square", "rolls": [{"for": "punch", "dice": "1d20+2", "vs": 14}]})
        with self.assertRaises(RulingError):
            t.rule({"actor": "Dockhand", "uses": ["aoo"], "cite": ["x"], "why": "again"})
        with self.assertRaises(RulingError):
            t.rule({"actor": "Dockhand", "uses": ["standard"], "cite": ["x"], "why": "not its turn"})

    def test_cite_and_why_required(self):
        t = table()
        with self.assertRaises(RulingError):
            t.rule({"actor": t.current(), "uses": ["standard"], "cite": [], "why": "w"})
        with self.assertRaises(RulingError):
            t.rule({"actor": t.current(), "uses": ["standard"], "cite": ["x"], "why": ""})

    def test_conditions_expire_on_turn(self):
        t = table()
        actor = t.current()
        t.rule({"actor": actor, "uses": ["standard"], "cite": ["x"], "why": "w",
                "effects": [{"target": "Dockhand", "add": "dazed", "rounds": 1}]})
        self.assertEqual([c["name"] for c in t.tokens["Dockhand"]["conditions"]], ["dazed"])
        for _ in range(3):
            t.end_turn()
        self.assertEqual(t.current(), actor)
        self.assertEqual(t.tokens["Dockhand"]["conditions"], [])
        self.assertIn("no longer dazed", t.record[-1]["text"])

    def test_nonlethal_and_healing(self):
        t = table()
        a = t.current()
        t.rule({"actor": a, "uses": ["standard"], "cite": ["x"], "why": "w",
                "effects": [{"target": "Dockhand", "nonlethal": -5}, {"target": "Oswin", "hp": -4},
                            {"target": "Oswin", "hp": 10}]})
        self.assertEqual(t.tokens["Dockhand"]["nonlethal"], 5)
        self.assertEqual(t.tokens["Oswin"]["hp"], 20)  # healing stops at max

    def test_delay(self):
        t = table()
        first, second = t.order[0], t.order[1]
        t.delay(second, CITE, "waits to see")
        self.assertEqual(t.current(), second)
        self.assertEqual(t.order.index(first), t.order.index(second) + 1)

    def test_move_line(self):
        self.assertEqual(parse_move("MOVE Tamsin c4 D5"), ("Tamsin", ["C4", "D5"]))
        with self.assertRaises(RulingError):
            parse_move("WALK Tamsin C4")

    def test_replay_and_hash_chain(self):
        t = table()
        t.rule({"actor": t.current(), "uses": ["standard"], "cite": ["x"], "why": "w",
                "rolls": [{"for": "a swing", "dice": "1d20+1", "vs": 10,
                           "hit": [{"target": "Dockhand", "hp": "-1d6"}]}]})
        try:
            t.rule({"actor": t.current(), "uses": ["standard"], "cite": ["x"], "why": "refused"})
        except RulingError:
            pass
        t.end_turn()
        again = replay(t.inputs)
        self.assertEqual(again.head, t.head)
        self.assertEqual([e["text"] for e in again.record], [e["text"] for e in t.record])
        for prev, e in zip(t.record, t.record[1:]):
            self.assertEqual(e["prev"], prev["hash"])

    def test_natural_1_and_20(self):
        t = table()
        to_actor(t, "Tamsin")
        rolls = [{"for": f"attack {i}", "dice": "1d20+100", "vs": 50, "natural_1_and_20": True} for i in range(60)]
        rolls += [{"for": f"save {i}", "dice": "1d20-100", "vs": 5, "natural_1_and_20": True, "threat": 19}
                  for i in range(60)]
        e = t.rule({"actor": "Tamsin", "uses": ["free"], "cite": CITE, "why": "test", "rolls": rolls})
        seen = set()
        for r in e["data"]["rolls"]:
            seen.add(r["natural"])
            if r["natural"] == 1:
                self.assertEqual(r["result"], "miss")
            elif r["natural"] == 20:
                self.assertEqual(r["result"], "hit")
            else:
                self.assertEqual(r["result"], "hit" if r["total"] >= r["vs"] else "miss")
        self.assertTrue({1, 20} <= seen)
        self.assertIn("always fails", e["text"])

    def test_export_has_a_frame_per_entry(self):
        t = table()
        to_actor(t, "Tamsin")
        t.rule({"actor": "Tamsin", "uses": ["move"], "path": ["C2"], "cite": CITE, "why": "w"})
        x = t.export()
        self.assertEqual(len(x["frames"]), len(x["record"]))
        self.assertEqual(x["frames"][-1]["tokens"]["Tamsin"]["pos"], [2, 1])
        self.assertEqual(x["head"], t.record[-1]["hash"])
        replayed = replay(t.inputs).export()
        self.assertEqual(replayed["frames"], x["frames"])

    def test_view_draws_tokens(self):
        v = table().view()
        self.assertIn("A B C D E F G", v)
        self.assertIn("t", v.splitlines()[2])


if __name__ == "__main__":
    unittest.main()
