import importlib.util
import unittest
import zipfile
from pathlib import Path

PLAY = Path(__file__).resolve().parent.parent / "docs" / "play"


class WebBundleTests(unittest.TestCase):
    def test_the_zip_the_page_loads_matches_the_engine(self):
        """If this fails, run: python docs/play/build.py"""
        spec = importlib.util.spec_from_file_location("play_build", PLAY / "build.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with zipfile.ZipFile(PLAY / "many_earths.zip") as z:
            self.assertEqual(sorted(z.namelist()), sorted(n for n, _ in mod.files()))
            for name, p in mod.files():
                self.assertEqual(z.read(name), Path(p).read_bytes(), name)

    def test_the_page_has_one_outside_script_and_it_is_pinned(self):
        html = (PLAY / "index.html").read_text()
        self.assertEqual(html.count('<script src="https://'), 1)
        self.assertIn("integrity=", html)
