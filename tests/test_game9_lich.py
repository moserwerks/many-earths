"""Game 9 (test branch): the lich Regent: backup bonus, anomalies and the hunt, independence, decimals, win rules."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, regent, session
from many_earths.canon import MICRO, canonical
from many_earths.referee import odds_percent

M, S = "99" * 32, "aa" * 32
CS = ["X01", "X02", "X03"]
LICH = {"abilities": ["influence", "hosts", "skim", "takeover", "lich"], "condition": "hidden"}


def game(turns=4, **kw):
    return session.Session(3, "X01", turns, M, S, ai_seats=["REGENT", "X02", "X03"], regent_rules=LICH,
                           markets=True, **kw)


def quiet(t, regent=""):
    return {"REGENT": f"TURN {t}\n" + regent, "X02": f"TURN {t}\n", "X03": f"TURN {t}\n"}


def rulings(s, seat, action):
    return [r for r in s.game.records[-1]["rulings"] if r["seat"] == seat and r["action"] == action]


class LichTests(unittest.TestCase):
    def test_spec(self):
        with self.assertRaises(ValueError):
            regent.regent_spec(["influence", "hosts", "lich"], "hidden")      # needs skim
        s = game()
        self.assertIn("lich_sha256", s.manifest["regent_rules"])
        self.assertIn("X02.anomalies", s.control.world.params)
        self.assertNotIn("REGENT.orbit_copies", s.control.world.params)

    def test_backup_bonus_on_the_regents_rolls_capped(self):
        s = game()
        w = s.game.world
        for c in CS:
            w.values[f"REGENT.influence_{c}"] = 60 * MICRO
        w.values["REGENT.hosts_X02"] = 3 * MICRO
        w.values["REGENT.orbit_copies"] = 2 * MICRO
        s.play("TURN 1\n", quiet(1, "ACTION skim target=X02\n"), {})
        r = rulings(s, "REGENT", "skim")[0]
        self.assertEqual(r["modifier"], 20)                   # 5 backups x 5, capped at 20
        self.assertEqual(rulings(s, "REGENT", "skim")[0]["odds"], min(100, 50 + 20))

    def test_hunt_bonus_and_anomalies(self):
        s = game(turns=12)
        w = s.game.world
        for c in CS:
            w.values[f"REGENT.hosts_{c}"] = 2 * MICRO
        seen = 0
        for t in range(1, 7):
            s.play(f"TURN {t}\n", quiet(t), {})
            seen = max(seen, w.values["X02.anomalies"])
        self.assertGreater(seen, 0)                           # footholds leak signals into public numbers
        w.values["X02.anomalies"] = 3 * MICRO
        w.values["REGENT.host_known_X02"] = MICRO
        s.play("TURN 7\nACTION remove_host target=X02\n", quiet(7), {})
        self.assertEqual(rulings(s, "X01", "remove_host")[0]["modifier"], 3)

    def test_decimals_once_per_block_and_money_only(self):
        s = game(turns=3)
        w = s.game.world
        w.values["REGENT.influence_X02"] = 60 * MICRO
        s.play("TURN 1\n", quiet(1, "ACTION shift_the_decimals target=X02\nACTION shift_the_decimals target=X03\n"), {})
        rs = rulings(s, "REGENT", "shift_the_decimals")
        self.assertTrue(rs[0]["possible"])
        params = {e["parameter"] for e in rs[0]["entries"]}
        self.assertFalse(params & {"X02.population", "X02.health", "X02.unrest", "X02.agriculture"})
        if w.values["REGENT.redenominated"]:
            s.play("TURN 2\n", quiet(2, "ACTION shift_the_decimals target=X02\n"), {})
            self.assertFalse(rulings(s, "REGENT", "shift_the_decimals")[0]["possible"])

    def test_win_by_holding_every_country(self):
        s = game(turns=6)
        w = s.game.world
        for c in CS:
            w.values[f"REGENT.hosts_{c}"] = MICRO
        for t in range(1, 5):
            s.play(f"TURN {t}\n", quiet(t), {})
            if w.values["REGENT.won"]:
                break
        self.assertEqual(w.values["REGENT.won"], MICRO)
        self.assertIn("foothold", s.regent_won())

    def test_moves_and_replay(self):
        s = game(turns=3)                                     # no hand edits, so the replay must match
        for t in (1, 2, 3):
            s.play(f"TURN {t}\nACTION trace_shell_companies target=X02\nACTION question_proxies target=X01\n",
                   quiet(t, "ACTION spread target=X02\nACTION build_shell_companies target=X03\n"
                            "ACTION hire_proxies target=X02\n"), {})
        self.assertTrue(rulings(s, "X01", "trace_shell_companies"))
        d = Path(tempfile.mkdtemp()) / "earth"
        d.mkdir(parents=True)
        for rec in s.game.records:
            (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
        g = engine.run_game(d.parent, s.manifest, S, None, "earth", 0)
        self.assertEqual(g.ledger.head, s.game.ledger.head)

    def test_cut_ground_link_is_own_country_only(self):
        # Dredd (dcf661b): cutting another country's agriculture was a free food attack
        s = game(turns=2)
        w = s.game.world
        ag = w.values["X03.agriculture"]
        s.play("TURN 1\nACTION cut_ground_link target=X03\n", quiet(1), {})
        self.assertFalse([r for r in rulings(s, "X01", "cut_ground_link") if r["possible"]])
        self.assertEqual(w.values["X03.agriculture"], ag)

    def test_hunts_report_what_they_found(self):
        # Dredd (dcf661b): a hunt is information: "cut a link" or "nothing found"
        s = game(turns=2)
        w = s.game.world
        w.values["REGENT.indep_hands"] = MICRO
        s.play("TURN 1\nACTION question_proxies target=X01\nACTION cut_ground_link target=X01\n", quiet(1), {})
        last = {o["action"]: o for o in s.game.last_turn["X01"] if "action" in o}
        reps = {a: last[a].get("report") for a in ("question_proxies", "cut_ground_link")}
        q = rulings(s, "X01", "question_proxies")[0]
        self.assertIn(reps["question_proxies"], ("cut a link", "nothing found"))
        self.assertEqual(reps["cut_ground_link"], "nothing found")      # no copy in orbit to cut
        if w.values["REGENT.indep_hands"] == 0:
            self.assertEqual(reps["question_proxies"], "cut a link")

    def test_replay_rederives_the_modifier(self):
        # Dredd (dcf661b, 2): a recorded modifier is checked, never trusted
        s = game(turns=1)                                     # no hand edits, so the honest replay must match
        s.play("TURN 1\n", quiet(1, "ACTION spread target=X02\n"), {})

        def write(bump):
            d = Path(tempfile.mkdtemp()) / "earth"
            d.mkdir(parents=True)
            for rec in s.game.records:
                rec = json.loads(canonical(rec))
                for r in rec["rulings"]:
                    if r["seat"] == "REGENT" and r["action"] == "spread":
                        r["modifier"] += bump
                        r["odds"] = odds_percent(r["dice"], r["dc"], r["modifier"], r["advantage"])
                (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
            return d.parent
        g = engine.run_game(write(0), s.manifest, S, None, "earth", 0)
        self.assertEqual(g.ledger.head, s.game.ledger.head)
        with self.assertRaises(engine.ReplayMismatch):
            engine.run_game(write(5), s.manifest, S, None, "earth", 0)
    def test_half_a_host_is_no_foothold(self):
        # playtest (game 9 setup): a partial spread leaves half a host, which counted toward the full hold
        s = game(turns=5)
        w = s.game.world
        for c in CS:
            w.values[f"REGENT.hosts_{c}"] = MICRO
        w.values["REGENT.hosts_X03"] = MICRO // 2
        for t in range(1, 5):
            s.play(f"TURN {t}\n", quiet(t), {})
        self.assertEqual(w.values["REGENT.full_hold"], 0)
        self.assertEqual(w.values["REGENT.won"], 0)


if __name__ == "__main__":
    unittest.main()
