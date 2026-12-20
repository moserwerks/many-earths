import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("check_rsvp", ROOT / ".github" / "scripts" / "check_rsvp.py")
check_rsvp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_rsvp)

GOOD = "| 2026-12-21 | Company | Example Lab | Language models | Hello from the lab. |"


class RsvpTests(unittest.TestCase):
    def setUp(self):
        self.base = (ROOT / "RSVP-LIST.md").read_text(encoding="utf-8")

    def test_existing_lines_are_valid(self):
        rows = [l for l in self.base.splitlines() if l.startswith("| 2")]
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(check_rsvp.parse_line(row), [], row)

    def test_good_line_passes(self):
        head = self.base.rstrip("\n") + "\n" + GOOD + "\n"
        self.assertEqual(check_rsvp.check(self.base, head, ["RSVP-LIST.md"]), [])

    def test_other_files_fail(self):
        head = self.base + GOOD + "\n"
        self.assertTrue(check_rsvp.check(self.base, head, ["RSVP-LIST.md", "README.md"]))

    def test_removed_line_fails(self):
        head = "\n".join(self.base.splitlines()[:-1]) + "\n" + GOOD + "\n"
        self.assertTrue(check_rsvp.check(self.base, head, ["RSVP-LIST.md"]))

    def test_bad_lines_fail(self):
        for bad in (
            "| 2026-13-40 | AI | X | Y | Z |",
            "| 2026-12-21 | Robot | X | Y | Z |",
            "| 2026-12-21 | AI | X | Y | see https://example.com |",
            "| 2026-12-21 | AI | X | Y | <b>hi</b> |",
            "| 2026-12-21 | AI | X | Y | " + "a" * 201 + " |",
            "| 2026-12-21 | AI | X | Y |",
            "| 2026-12-21 | AI | X\u200b | Y | Z |",
        ):
            self.assertTrue(check_rsvp.parse_line(bad), bad)


if __name__ == "__main__":
    unittest.main()
