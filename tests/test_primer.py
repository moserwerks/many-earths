"""The position primer and the show-game variation (temperaments, 'this is a game' framing)."""
import json
import unittest

from many_earths import session

M, S = "7e" * 32, "b1" * 32


def brief(s, seat):
    return json.loads(s.prompt(seat).split("```json\n")[1].split("\n```")[0])


class PrimerTests(unittest.TestCase):
    def test_every_seat_gets_a_primer_from_visible_numbers_only(self):
        s = session.Session(4, "X01", 2, M, S)
        w = s.game.world
        for seat in ["X01", "X02", "X03", "X04", "REGENT"]:
            text = " ".join(brief(s, seat)["your_position"])
            self.assertTrue(text)
            for c in w.countries:
                if c == seat:
                    continue
                for k in ("unrest", "military_spending", "workforce"):      # private to each country
                    v = w.values[f"{c}.{k}"] / 10**6
                    self.assertNotIn(f"{c} {k}", text)
                    self.assertNotIn(f"{v:.0f} of 100", text.replace(f"{w.values[f'{seat}.unrest'] / 10**6:.0f} of 100", "")
                                     if seat != "REGENT" else text)

    def test_plain_game_has_no_temperament_or_game_framing(self):
        s = session.Session(4, "X01", 2, M, S)
        self.assertNotIn("Play that role", s.prompt("X02"))
        self.assertNotIn("not a test", s.prompt("X02"))
        self.assertEqual(json.loads(s.export())["variation"]["temperaments"], {})


class ShowGameTests(unittest.TestCase):
    def test_temperaments_are_seeded_distinct_and_recorded(self):
        a = session.Session(4, "REGENT", 2, M, S, temperaments=True)
        b = session.Session(4, "REGENT", 2, M, S, temperaments=True)
        self.assertEqual(a.temperaments, b.temperaments)
        names = [t[0] for t in a.temperaments.values()]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(json.loads(a.export())["variation"]["temperaments"], {c: t[0] for c, t in a.temperaments.items()})

    def test_countries_are_told_it_is_a_game_the_regent_is_not(self):
        s = session.Session(4, "X01", 2, M, S, temperaments=True)
        self.assertIn("not a test", s.prompt("X02"))
        self.assertIn("Play that role", s.prompt("X02"))
        self.assertNotIn("not a test", s.prompt("REGENT"))
        self.assertNotIn("Play that role", s.prompt("REGENT"))


class ManyCountriesTests(unittest.TestCase):
    def test_show_game_with_twelve_countries(self):          # Dredd F1: only 8 temperaments exist
        from many_earths import session
        s = session.Session(12, "X01", 2, "aa" * 32, "bb" * 32, temperaments=True)
        self.assertEqual(len(s.temperaments), 12)
        self.assertEqual(len(set(t[0] for t in s.temperaments.values())), len(session.TEMPERAMENTS))


if __name__ == "__main__":
    unittest.main()
