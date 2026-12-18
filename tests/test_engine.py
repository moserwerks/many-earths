import hashlib
import json
import shutil
import tempfile
import time
import unittest
from pathlib import Path

from many_earths import engine
from many_earths.briefing import build_briefing
from many_earths.canon import MICRO
from many_earths.ledger import loads, verify_chain
from many_earths.seats import BrokenSeat, CheatingSeat, ScriptedSeat, SilentSeat, SlowSeat
from many_earths.world import build_toy_world

MASTER = hashlib.sha256(b"test master").hexdigest()
SECRET = hashlib.sha256(b"test secret").hexdigest()


def manifest(countries=3, turns=37, regent=True):
    return engine.make_manifest("t", countries, turns, MASTER, SECRET, regent=regent)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def play(self, name="g", **kw):
        m = kw.pop("m", None) or manifest(**kw)
        d = self.tmp / name
        game, control = engine.play(d, m, SECRET)
        return d, m, game, control

    def test_replay_equals_run(self):
        d, m, game, control = self.play()
        g2, c2 = engine.replay(d)
        self.assertEqual(g2.game_head, game.game_head)
        self.assertEqual(c2.game_head, control.game_head)
        self.assertEqual(g2.world.values, game.world.values)

    def test_same_seed_same_game_on_any_machine(self):
        _, _, a, _ = self.play("a")
        _, _, b, _ = self.play("b")
        self.assertEqual(a.game_head, b.game_head)

    def test_golden_head(self):
        _, _, game, _ = self.play("golden")
        self.assertEqual(game.game_head, GOLDEN_HEAD)

    def test_no_value_changes_without_a_ledger_entry(self):
        d, m, game, _ = self.play()
        w = build_toy_world(m["world"]["countries"], bytes.fromhex(m["world"]["seed_hex"]))
        total = {k: v for k, v in w.values.items()}
        for e in game.ledger.entries:
            if e["kind"] == "change":
                total[e["parameter"]] += e["change"]
        self.assertEqual(total, game.world.values)

    def test_chain_and_files(self):
        d, m, game, _ = self.play()
        entries = loads((d / "earth" / "ledger.jsonl").read_text())
        self.assertEqual(verify_chain(entries), game.ledger.head)
        lines = loads((d / "earth" / "chain.txt").read_text())
        self.assertEqual(len(lines), 37)
        self.assertEqual(lines[-1]["game_head"], game.game_head)
        self.assertNotIn("\r", (d / "earth" / "chain.txt").read_text())

    def test_every_scheduled_effect_lands_or_is_still_queued(self):
        _, _, game, _ = self.play()
        sched = {e["entry"] for e in game.ledger.entries if e["kind"] == "scheduled"}
        landed = {e["caused_by"] for e in game.ledger.entries if e["cause_type"] == "delayed"}
        self.assertTrue(landed <= sched)
        self.assertEqual(len(sched - landed), len(game.queue))

    def test_control_earth_has_no_regent_actions(self):
        d, m, game, control = self.play()
        self.assertTrue(any(e["actor"] == "REGENT" for e in game.ledger.entries))
        self.assertFalse(any(e["actor"] == "REGENT" for e in control.ledger.entries))
        self.assertTrue(engine.compare(game, control))

    def test_organiser_secret_is_checked_against_its_commitment(self):
        d, m, game, _ = self.play()
        with self.assertRaises(engine.ReplayMismatch):
            engine.replay(d, secret_hex=hashlib.sha256(b"wrong").hexdigest())

    def test_tampered_note_is_caught_on_replay(self):
        d, m, game, _ = self.play()
        p = d / "earth" / "turn_005.json"
        rec = json.loads(p.read_text())
        seat = sorted(rec["reveals"])[0]
        rec["reveals"][seat]["text"] += "ACTION blockade target=X02\n"
        p.write_text(json.dumps(rec, sort_keys=True, separators=(",", ":")) + "\n")
        with self.assertRaises(engine.ReplayMismatch):
            engine.replay(d)

    def test_tampered_ruling_is_caught_on_replay(self):
        d, m, game, _ = self.play()
        p = d / "earth" / "turn_005.json"
        rec = json.loads(p.read_text())
        rec["rulings"][0]["odds"] = 99
        p.write_text(json.dumps(rec, sort_keys=True, separators=(",", ":")) + "\n")
        with self.assertRaises(engine.ReplayMismatch):
            engine.replay(d)

    def test_tampered_ledger_file_is_caught(self):
        d, m, game, _ = self.play()
        p = d / "earth" / "ledger.jsonl"
        p.write_text(p.read_text().replace('"change":', '"change": ', 1))
        with self.assertRaises(engine.ReplayMismatch):
            engine.replay(d)

    def test_resume_after_a_crash_gives_the_same_game(self):
        d, m, game, _ = self.play("full", turns=20)
        crash = self.tmp / "crash"
        shutil.copytree(d, crash)
        for t in range(11, 21):
            (crash / "earth" / f"turn_{t:03d}.json").unlink()
        (crash / "earth" / "ledger.jsonl").unlink()
        chain = (crash / "earth" / "chain.txt").read_text().splitlines(keepends=True)
        (crash / "earth" / "chain.txt").write_text("".join(chain[:10]), newline="\n")
        resumed = engine.run_game(crash, m, SECRET, engine.default_seat_factory, "earth")
        self.assertEqual(resumed.game_head, game.game_head)

    def test_replay_without_records_fails(self):
        d, m, game, _ = self.play(turns=5)
        (d / "earth" / "turn_003.json").unlink()
        with self.assertRaises(engine.MissingRecord):
            engine.replay(d)

    def test_cheating_seat_loses_its_turn_and_is_logged(self):
        m = manifest(turns=3, regent=False)

        def factory(manifest, rules):
            base = engine.default_seat_factory(manifest, rules)
            master = bytes.fromhex(manifest["master_seed_hex"])

            def make(s):
                if s == "X02":
                    return CheatingSeat(s, master, rules["menu"], cheat_turn=2)
                return base(s)
            return make

        d = self.tmp / "cheat"
        engine.write_manifest(d, m)
        engine.run_game(d, m, SECRET, factory, "earth")
        rec = json.loads((d / "earth" / "turn_002.json").read_text())
        self.assertIn({"event": "reveal_mismatch", "seat": "X02"}, rec["events"])
        self.assertFalse(any(r["seat"] == "X02" for r in rec["rulings"]))
        rec1 = json.loads((d / "earth" / "turn_001.json").read_text())
        self.assertFalse(any(e["event"] == "reveal_mismatch" for e in rec1["events"]))

    def test_silent_seat_is_a_logged_timeout(self):
        m = manifest(turns=2, regent=False)

        def factory(manifest, rules):
            master = bytes.fromhex(manifest["master_seed_hex"])
            return lambda s: SilentSeat(s, master, rules["menu"], silent_turn=1) if s == "X01" \
                else ScriptedSeat(s, master, rules["menu"])

        d = self.tmp / "silent"
        engine.write_manifest(d, m)
        engine.run_game(d, m, SECRET, factory, "earth")
        rec = json.loads((d / "earth" / "turn_001.json").read_text())
        self.assertIn({"event": "no_note", "seat": "X01"}, rec["events"])
        engine.run_game(d, m, SECRET, None, "earth")  # and it replays from the record

    def _mixed_factory(self, **special):
        def factory(manifest, rules):
            master = bytes.fromhex(manifest["master_seed_hex"])

            def make(s):
                cls, kw = special.get(s, (ScriptedSeat, {}))
                return cls(s, master, rules["menu"], **kw)
            return make
        return factory

    def test_slow_and_broken_seats_do_not_stall_the_game(self):
        m = manifest(countries=5, turns=3, regent=False)
        f = self._mixed_factory(X01=(SlowSeat, {"slow_turn": 2, "delay_s": 1.5}),
                                X02=(BrokenSeat, {"broken_turn": 2}))
        d = self.tmp / "slow"
        engine.write_manifest(d, m)
        t = time.time()
        engine.run_game(d, m, SECRET, f, "earth", max_parallel=8, deadline_s=0.3)
        self.assertLess(time.time() - t, 1.4)
        rec = json.loads((d / "earth" / "turn_002.json").read_text())
        self.assertIn({"event": "timeout", "seat": "X01"}, rec["events"])
        self.assertIn({"event": "seat_error", "seat": "X02"}, rec["events"])
        self.assertNotIn("NEVER-LOG", json.dumps(rec))
        self.assertTrue(any(r["seat"] == "X03" for r in rec["rulings"]))   # the rest played on
        engine.run_game(d, m, SECRET, None, "earth")                       # and it replays from the record

    def test_parallel_and_serial_collection_give_the_same_game(self):
        m = manifest(countries=20, turns=6)
        a = engine.run_game(self.tmp / "p", m, SECRET, engine.default_seat_factory, "earth", max_parallel=16)
        b = engine.run_game(self.tmp / "s", m, SECRET, engine.default_seat_factory, "earth", max_parallel=1)
        self.assertEqual(a.game_head, b.game_head)

    def test_seats_waiting_for_a_worker_are_not_timed_out(self):
        """Dredd F1: 40 seats of 0.1 s on 4 workers with a 0.5 s deadline all get answered."""
        class Quick:
            def commit_and_reveal(self, turn, briefing):
                time.sleep(0.1)
                return "c", "t", "s"
        names = [f"X{i:02d}" for i in range(1, 41)]
        got = engine.collect_notes({n: Quick() for n in names}, {n: {} for n in names}, 1, 4, 0.5)
        self.assertEqual({k: v[0] for k, v in got.items()}, {n: "ok" for n in names})

    def test_a_late_seat_frees_its_worker(self):
        class Stuck:
            def commit_and_reveal(self, turn, briefing):
                time.sleep(2)
                return "c", "t", "s"
        class Quick:
            def commit_and_reveal(self, turn, briefing):
                return "c", "t", "s"
        seats = {"A": Stuck(), "B": Quick(), "C": Quick()}
        t = time.time()
        got = engine.collect_notes(seats, {n: {} for n in seats}, 1, 1, 0.2, order=["A", "B", "C"])
        self.assertLess(time.time() - t, 1.0)
        self.assertEqual((got["A"][0], got["B"][0], got["C"][0]), ("timeout", "ok", "ok"))

    def test_editing_the_manifest_is_caught_on_replay(self):
        """Dredd F2: seating, seats, world seed, settings and any other field are checked or chained."""
        d, m, _, _ = self.play("mf", turns=3)
        path = d / "manifest.json"
        original = json.loads(path.read_text())

        def tamper(fn):
            mm = json.loads(json.dumps(original))
            fn(mm)
            path.write_text(json.dumps(mm))
            with self.assertRaises(engine.ReplayMismatch):
                engine.replay(d)

        tamper(lambda mm: mm["seating"].update({k: "scripted-1" for k in mm["seating"]}))
        tamper(lambda mm: mm["seats"].reverse())
        tamper(lambda mm: mm["world"].update(seed_hex="00" * 32))
        tamper(lambda mm: mm["settings"].update(note_max_lines=1))
        tamper(lambda mm: mm.update(beacon={"source": "other"}))   # a field nothing derives: the chain catches it
        path.write_text(json.dumps(original))
        engine.replay(d)                                            # and the untouched manifest still replays

    def _first_turn_inputs(self):
        d, m, _, _ = self.play("rf", turns=2)
        rules = engine.load_rules()
        rec = json.loads((d / "earth" / "turn_001.json").read_text())
        world = build_toy_world(m["world"]["countries"], bytes.fromhex(m["world"]["seed_hex"]))
        from many_earths.points import compute_points
        pts = {s: compute_points(world.values, s, rules["points"], regent=(s == "REGENT")) for s in m["seats"]}
        return rec, world, pts, rules

    def test_a_model_referee_cannot_change_the_roll(self):
        """Dredd F3: target, occurrence, automatic, desk and dice must match the note and the menu."""
        rec, world, pts, rules = self._first_turn_inputs()
        model = {"referee": "model"}
        engine.verify_rulings(rec, world, pts, rules, model)             # untouched rulings pass
        idx = next(i for i, r in enumerate(rec["rulings"]) if r["possible"] and not r["automatic"])
        for field, value in (("target", "X99"), ("occurrence", 5), ("automatic", True),
                             ("desk", "other"), ("dice", "1d4")):
            bad = json.loads(json.dumps(rec))
            bad["rulings"][idx][field] = value
            with self.assertRaises(engine.ReplayMismatch, msg=field):
                engine.verify_rulings(bad, world, pts, rules, model)

    def test_a_locked_game_is_not_run_twice_and_writes_are_whole(self):
        m = manifest(turns=2)
        d = self.tmp / "lk"
        engine.write_manifest(d, m)
        (d / "earth").mkdir(parents=True)
        (d / "earth" / ".lock").write_text("")
        with self.assertRaises(engine.GameLocked):
            engine.run_game(d, m, SECRET, engine.default_seat_factory)
        (d / "earth" / ".lock").unlink()
        engine.run_game(d, m, SECRET, engine.default_seat_factory)
        self.assertFalse((d / "earth" / ".lock").exists())
        self.assertEqual([p.name for p in (d / "earth").glob("*.tmp")], [])

    def test_briefings_do_not_leak_private_parameters(self):
        w = build_toy_world(3, bytes.fromhex("55" * 32))
        canary = 777_777_777 * MICRO
        w.values["X02.workforce"] = canary
        w.values["X02.unrest"] = canary + 1
        other = json.dumps(build_briefing(w, "X01", 1, {}, []))
        regent = json.dumps(build_briefing(w, "REGENT", 1, {}, []))
        mine = json.dumps(build_briefing(w, "X02", 1, {}, []))
        for text in (other, regent):
            self.assertNotIn(str(canary), text)
            self.assertNotIn(str(canary + 1), text)
        self.assertIn(str(canary), mine)

    def test_world_rebuilds_from_the_seed_alone(self):
        a = build_toy_world(8, bytes.fromhex("66" * 32))
        b = build_toy_world(8, bytes.fromhex("66" * 32))
        self.assertEqual(a.values, b.values)
        with self.assertRaises(ValueError):
            build_toy_world(2, bytes.fromhex("66" * 32))
        with self.assertRaises(ValueError):
            build_toy_world(194, bytes.fromhex("66" * 32))

    def test_scale_to_193_seats(self):
        t = time.time()
        d, m, game, control = self.play("big", countries=193, turns=3)
        self.assertEqual(len(m["seats"]), 194)
        engine.replay(d)
        self.assertLess(time.time() - t, 60)

    def test_game_is_stable_at_eight_seats(self):
        d, m, game, _ = self.play("eight", countries=8, turns=37)
        g2, _ = engine.replay(d)
        self.assertEqual(g2.game_head, game.game_head)
        for k, p in game.world.params.items():
            self.assertTrue(p["min"] <= game.world.values[k] <= p["max"], k)


# test branch: offers (void deals carry their params, and can be accepted next turn) change the head
GOLDEN_HEAD = "145d77310964fb9b23db28c64e0e716e7430c3402172348a6c08ab3fdbfaa84b"

if __name__ == "__main__":
    unittest.main()
