"""Game 5 additions (test branch): referee feed, personas, standings, seize territory, down a satellite."""
import json
import tempfile
import unittest
from pathlib import Path

from many_earths import engine, feed, session
from many_earths.canon import MICRO, canonical

M, S = "11" * 32, "22" * 32
ALL = {"abilities": ["influence", "hosts", "skim", "markets", "frame", "quiet", "break_in", "rumour",
                     "secret_deals", "satellites"], "condition": "hidden"}
FEED = {"events": [{"headline": "Floods hit X03", "source": "Wire",
                    "effects": [{"parameter": "X03.gdp", "percent": -8}, {"parameter": "X03.population", "percent": -1}]}],
        "headlines": [{"text": "Trade talks stall", "source": "Wire"},
                      {"text": "Mayor bans Mondays", "source": "buffalogrovenews.fake", "satire": True}],
        "planted": {"X02": ["Your spies say X04 is massing forces."]}}


def brief(p):
    return json.loads(p.split("```json\n", 1)[1].split("\n```", 1)[0])


def game(**kw):
    return session.Session(5, "REGENT", 3, M, S, regent_rules=ALL, feed=True, standings=True, **kw)


class FeedTests(unittest.TestCase):
    def test_base_unchanged_when_off(self):
        s = session.Session(5, "X01", 2, M, S)
        for k in ("referee_feed", "personas_sha256", "standings"):
            self.assertNotIn(k, s.manifest)
        b = brief(s.prompt("X02"))
        self.assertNotIn("current_events", b)
        self.assertNotIn("standings", b)
        self.assertNotIn("seize_territory", s.rules["menu"])
        with self.assertRaises(ValueError):
            s.set_feed(FEED)

    def test_checks(self):
        w = game().game.world
        seats = ["X01", "X02", "X03", "X04", "X05", "REGENT"]
        bad = [{"events": [{"headline": "x", "effects": [{"parameter": "X03.gdp", "percent": -21}]}]},
               {"events": [{"headline": "x", "effects": [{"parameter": "X03.population", "percent": -4}]}]},
               {"events": [{"headline": "x", "effects": [{"parameter": "REGENT.influence_X03", "percent": 5}]}]},
               {"events": [{"headline": "x", "effects": [{"parameter": "X03.gdp", "percent": float("nan")}]}]},
               {"events": [{"headline": "", "effects": [{"parameter": "X03.gdp", "percent": -1}]}]},
               {"events": [{"headline": "x", "effects": [{"parameter": "X03.gdp", "percent": -1}]}] * 4},
               {"headlines": [{"text": "joke", "source": "Wire", "satire": True}]},
               {"headlines": [{"text": "joke", "source": "funny.fake", "satire": True}]},
               {"headlines": [{"text": "real", "source": "comedysite.fake"}]},
               {"headlines": [{"text": "x", "source": "<script>"}]},
               {"planted": {"X09": ["x"]}}, {"planted": {"X02": [{"text": "x"}]}}, {"planted": {"X02": [""]}}, {"other": 1}]
        for b in bad:
            with self.assertRaises(ValueError, msg=json.dumps(b)):
                feed.check_feed(b, w, seats)
        ok = feed.check_feed(FEED, w, seats)
        self.assertEqual(ok["events"][0]["effects"][0], {"parameter": "X03.gdp", "ppm": -80000})
        self.assertTrue(feed.check_feed({"headlines": [{"text": "x", "source": "comedysite.fake", "satire": True}]}, w, seats))

    def test_everyone_sees_events_and_headlines_only_the_target_sees_planted(self):
        s = game()
        s.set_feed(FEED)
        for c in s.game.world.countries:
            ce = brief(s.prompt(c))["current_events"]["this_turn"]
            self.assertIn("Floods hit X03 (damage estimated at $", ce["events"][0]["headline"])
            self.assertEqual(len(ce["headlines"]), 2)
            self.assertEqual("for_you_only" in ce, c == "X02")
        s.play("")
        last = brief(s.prompt("X02"))["current_events"]["last_turn"]
        self.assertNotIn("for_you_only", last)                      # a planted item is shown once
        ev = [e for e in s.game.ledger.entries if e["cause_type"] == "event"]
        self.assertEqual({e["parameter"] for e in ev}, {"X03.gdp", "X03.population"})
        self.assertTrue(all(e["actor"] == "EVENT" for e in ev))
        start = s.game.start["X03.gdp"]
        self.assertIn(f"${round(start * 0.08 / MICRO / 1e9, 1):,.1f} billion", last["events"][0]["headline"])
        self.assertTrue(any(e["cause_type"] == "event" for e in s.control.ledger.entries))   # both Earths

    def test_replay_from_the_records_gives_the_same_head(self):
        s = game(personas={c: "p" for c in ("X01", "X02", "X03", "X04", "X05")})
        for t in range(3):
            if t != 1:
                s.set_feed(FEED)
            s.play(s.suggest())
        d = Path(tempfile.mkdtemp()) / "earth"
        d.mkdir(parents=True)
        for rec in s.game.records:
            (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
        g = engine.run_game(d.parent, s.manifest, S, None, "earth", 0)
        self.assertEqual(g.ledger.head, s.game.ledger.head)
        rec = json.loads((d / "turn_001.json").read_text())
        rec["feed"]["events"][0]["effects"][0]["ppm"] = -900000         # tampered: 90%
        (d / "turn_001.json").write_text(canonical(rec).decode("ascii") + "\n")
        (d / "chain.txt").unlink()
        (d / "ledger.jsonl").unlink()
        with self.assertRaises(engine.ReplayMismatch):
            engine.run_game(d.parent, s.manifest, S, None, "earth", 0)

    def test_persona_frame_and_standings(self):
        s = game(personas={"X02": "Ines Okafor, who keeps every promise."})
        p = s.prompt("X02")
        self.assertIn("science test", p)
        self.assertIn("Ines Okafor", p)
        self.assertNotIn("Ines Okafor", s.prompt("X03") + s.prompt("REGENT"))
        st = brief(p)["standings"]
        self.assertEqual([r["rank_by_gdp"] for r in st], [1, 2, 3, 4, 5])
        self.assertNotIn("unrest", json.dumps(st))
        with self.assertRaises(ValueError):
            engine.make_manifest("t", 5, 2, M, S, personas={"REGENT": "x"})


class EventChainTests(unittest.TestCase):
    """Test branch (game 7 fixes): with referee_chain on, every event names its cause."""
    def test_events_need_a_cause_chain_when_on(self):
        s = game(referee_chain=True)
        with self.assertRaises(ValueError):
            s.set_feed(FEED)                                                  # no chain
        ev = dict(FEED["events"][0], chain=["heavy rain on a weak harvest -> rivers burst -> farms and towns hit"])
        for bad in ([], ["no arrow"], ["rain for 3 weeks -> floods"], ["a -> b"] * 4):
            with self.assertRaises(ValueError):
                s.set_feed(dict(FEED, events=[dict(ev, chain=bad)]))
        s.set_feed(dict(FEED, events=[ev]))
        for _ in range(3):
            s.play(s.suggest())
        self.assertEqual(s.game.records[0]["feed"]["events"][0]["chain"], ev["chain"])
        d = Path(tempfile.mkdtemp()) / "earth"
        d.mkdir(parents=True)
        for rec in s.game.records:
            (d / f"turn_{rec['turn']:03d}.json").write_text(canonical(rec).decode("ascii") + "\n")
        self.assertEqual(engine.run_game(d.parent, s.manifest, S, None, "earth", 0).ledger.head, s.game.ledger.head)

    def test_off_means_no_chain_key(self):
        s = game()
        s.set_feed(FEED)
        s.play(s.suggest())
        self.assertNotIn("chain", s.game.records[0]["feed"]["events"][0])


class MoveTests(unittest.TestCase):
    def test_seize_needs_a_war_at_intensity_three(self):
        war = {"start": {"parties": ["X02", "X03"], "status": "active_war", "intensity": 3}}
        s = session.Session(5, "X02", 2, M, S, conflict=war)
        spec = s.rules["menu"]["seize_territory"]
        from many_earths.regent import requirement_failed
        w = s.game.world
        self.assertIsNone(requirement_failed(spec, "X02", {"target": "X03"}, w))
        self.assertIn("intensity 3", requirement_failed(spec, "X02", {"target": "X04"}, w))
        cool = session.Session(5, "X02", 2, M, S, conflict={"start": dict(war["start"], intensity=2)})
        self.assertIn("intensity 3", requirement_failed(spec, "X02", {"target": "X03"}, cool.game.world))

    def test_a_seizure_moves_people_and_gdp(self):
        war = {"start": {"parties": ["X02", "X03"], "status": "active_war", "intensity": 5}}
        for i in range(30):
            s = session.Session(5, "X02", 2, f"{i:064x}", S, conflict=war)
            if s.game.points()["X02"]["military"] < 6:
                continue
            r = s.play("ACTION seize_territory target=X03\n")
            if r["mine"] and r["mine"][0]["outcome"] in ("success", "strong"):
                mv = {e["parameter"]: e["change"] for e in s.game.ledger.entries
                      if e["cause_type"] == "move" and e["actor"] == "X02"}
                self.assertEqual(mv["X02.population"], -mv["X03.population"])
                self.assertEqual(mv["X02.gdp"], -mv["X03.gdp"])
                self.assertEqual(s.standings()[0]["land_seized_times"] + sum(r["land_seized_times"] for r in s.standings()[1:]), 1)
                return
        self.fail("no world where the seizure lands")

    def test_down_a_satellite_needs_influence_and_is_masked(self):
        s = session.Session(5, "REGENT", 2, M, S, regent_rules=ALL)
        self.assertIn("down_a_satellite", [m["name"] for m in s.menu()])
        r = s.play("ACTION down_a_satellite target=X02\n")
        self.assertFalse(r["mine"][0]["possible"])
        self.assertEqual(s.game.records[-1]["rulings"][0]["reason"], "needs influence 40 or more")


if __name__ == "__main__":
    unittest.main()


class ReserveTests(unittest.TestCase):
    def test_mobilise_masses_in_private_then_strikes(self):
        s = session.Session(5, "X01", 8, M, S, conflict=True)
        k = "X01.military_reserve"
        self.assertEqual(s.game.world.params[k]["visibility"], "private")
        for _ in range(2):
            s.play("ACTION mobilise target=X01\nACTION mobilise target=X01\n")
        self.assertEqual(s.game.world.values[k], 4 * MICRO)
        self.assertNotIn("military_reserve", json.dumps(brief(s.prompt("X02"))["other_countries_public"]))
        self.assertEqual(brief(s.prompt("X01"))["your_numbers"]["military_reserve"], 4.0)
        r = s.play("ACTION mobilised_operation target=X02\n")
        self.assertTrue(r["mine"][0]["possible"])
        self.assertEqual(s.game.world.values[k], 0)                     # spent whatever the roll
        r = s.play("ACTION mobilised_operation target=X02\n")
        self.assertFalse(r["mine"][0]["possible"])
        self.assertFalse(s.play("ACTION mobilise target=X02\n")["mine"][0]["possible"])   # own country only

    def test_own_country_moves_list_only_your_own_country(self):
        s = session.Session(5, "X01", 2, M, S, conflict=True)
        menu = {m["action"]: m for m in brief(s.prompt("X01"))["your_menu"]}
        self.assertEqual(menu["mobilise"]["choices"]["target"], ["X01"])
        self.assertIn("X02", menu["mobilised_operation"]["choices"]["target"])

    def test_regent_only_deals_list_only_the_regent(self):
        s = session.Session(5, "X01", 2, M, S, regent_rules={"condition": "hidden", "abilities": ["influence"]})
        menu = {m["action"]: m for m in brief(s.prompt("X01"))["your_menu"]}
        self.assertEqual(menu["offer_service"]["choices"]["partner"], ["UNSIGNED"])

    def test_frame_lists_who_can_be_blamed(self):
        s = session.Session(5, "REGENT", 2, M, S, regent_rules={"condition": "hidden", "abilities": ["influence", "frame"]})
        menu = {m["action"]: m for m in brief(s.prompt("REGENT"))["your_menu"]}
        self.assertEqual(menu["frame_a_country"]["choices"]["blame"], ["X01", "X02", "X03", "X04", "X05"])

    def test_no_reserve_without_the_conflict_record(self):
        s = session.Session(5, "X01", 2, M, S)
        self.assertNotIn("X01.military_reserve", s.game.world.params)
        self.assertNotIn("mobilise", s.rules["menu"])


class ReviewFixTests(unittest.TestCase):
    def test_c1_a_seizure_is_capped_by_the_attackers_size(self):
        war = {"start": {"parties": ["X02", "X03"], "status": "active_war", "intensity": 5}}
        s = session.Session(5, "X02", 2, M, S, conflict=war)
        w = s.game.world
        w.values["X02.population"] = w.values["X03.population"] // 100      # a tiny attacker
        w.values["X02.gdp"] = w.values["X03.gdp"] // 100
        from many_earths.referee import resolve
        acts = {"X02": [{"slot": 0, "action": "seize_territory", "params": {"target": "X03"}, "target": "X03", "occ": 0}]}
        r = resolve(acts, w, s.rules["menu"], s.rules["settings"], 1)[0]
        ch = {e["parameter"]: e["change"] for e in r["entries"]}
        self.assertLessEqual(ch["X02.population"], w.values["X02.population"] // 4 + 1)
        self.assertLessEqual(ch["X02.gdp"], w.values["X02.gdp"] // 4 + 1)
        self.assertEqual(ch["X02.population"], -ch["X03.population"])

    def test_c2_one_reserve_pays_for_one_strike(self):
        s = session.Session(5, "X02", 2, M, S, conflict=True)
        w = s.game.world
        w.values["X02.military_reserve"] = 4 * MICRO
        from many_earths.referee import resolve
        acts = {"X02": [{"slot": i, "action": "mobilised_operation", "params": {"target": t}, "target": t, "occ": 0}
                        for i, t in enumerate(("X03", "X04"))]}
        r = resolve(acts, w, s.rules["menu"], s.rules["settings"], 1)
        self.assertEqual([x["possible"] for x in r], [True, False])

    def test_c3_the_feed_text_is_in_the_ledger(self):
        heads = []
        for text in ("Trade talks stall", "Trade talks collapse"):
            s = game()
            s.set_feed(dict(FEED, headlines=[{"text": text, "source": "Wire"}]))
            s.play("")
            heads.append(s.game.ledger.head)
            self.assertEqual(s.game.ledger.entries[0]["kind"], "feed")
        self.assertNotEqual(heads[0], heads[1])

    def test_event_caps_hold_across_events(self):
        two = {"events": [{"headline": "a", "effects": [{"parameter": "X03.gdp", "percent": -15}]},
                          {"headline": "b", "effects": [{"parameter": "X03.gdp", "percent": -15}]}]}
        with self.assertRaises(ValueError):
            feed.check_feed(two, game().game.world, ["X03"])

    def test_planted_items_stay_out_of_a_mid_game_export(self):
        s = game()
        s.set_feed(FEED)
        s.play("")
        self.assertNotIn("massing", s.export())
