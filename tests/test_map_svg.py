"""The show's map picture: same facts as the seats' text map, deterministic."""
import unittest

from many_earths import map_svg
from many_earths.mapping import map_spec

MAP = map_spec({"countries": {
    "X01": {"coast": True, "borders": ["X03", "X05", "X04"], "oil": True},
    "X02": {"coast": False, "borders": ["X06", "X05", "X03"], "oil": False},
    "X03": {"coast": True, "borders": ["X02", "X06", "X01"], "oil": False},
    "X04": {"coast": True, "borders": ["X06", "X05", "X01"], "oil": False},
    "X05": {"coast": False, "borders": ["X02", "X01", "X04"], "oil": False},
    "X06": {"coast": True, "borders": ["X02", "X03", "X04"], "oil": False}}}, ["X01", "X02", "X03", "X04", "X05", "X06"])


class MapSvgTests(unittest.TestCase):
    def test_picture(self):
        a = map_svg.render(MAP, {"X01": "Kestrava <&>"})
        self.assertEqual(a, map_svg.render(MAP, {"X01": "Kestrava <&>"}))
        self.assertIn("Kestrava &lt;&amp;&gt;", a)
        self.assertEqual(a.count("<circle"), 6)
        self.assertEqual(a.count('stroke-dasharray'), 9)          # nine borders
        self.assertNotIn("<script", a)
        pos, _ = map_svg.layout(MAP)
        self.assertLess(pos["X02"][1], pos["X01"][1])              # inland above the coast
        b = map_svg.render(MAP, values={"X02.sea_access": 1_000_000})
        self.assertEqual(b.count("ships by sea"), 5)               # X02 leased a port


if __name__ == "__main__":
    unittest.main()
