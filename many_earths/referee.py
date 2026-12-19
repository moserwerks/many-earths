"""Stub referee: odds and effect templates come from the rules, not from a model.

A desk sets odds. Effect sizes come from the action menu (a template, in parts
per million of the target's value) and code caps every change. The real
referee service (M8) must return the same Ruling shape.
"""
from .canon import MICRO, round_div
from .dice import ADVANTAGE, MAX_MODIFIER, choose_dc, dice_range, odds_percent, parse_spec
from .validator import spec_of


class RulingError(Exception):
    pass


def check_ruling(r: dict, world, menu: dict, settings: dict, action=None):
    """Check one ruling. With `action` (the parsed note line it answers), the fields that decide the
    roll must match the note and the menu, so a referee cannot shop for a die (Dredd F3)."""
    spec = spec_of(action, menu) if action is not None else menu[r["action"]]
    if action is not None:
        is_open = action["action"] == "attempt"            # the referee picks the desk and dice of an open move
        same = (r["action"] == action["action"] and r["slot"] == action["slot"]
                and r["target"] == action["target"] and r["occurrence"] == action["occ"]
                and r["automatic"] == spec["automatic"]
                and (is_open or (r["desk"] == spec["desk"] and r["dice"] == spec.get("dice", "1d100"))))
        if not same:
            raise RulingError("target, occurrence, desk, automatic or dice differ from the note and the menu")
    try:
        n, sides = parse_spec(r["dice"])
    except ValueError as e:
        raise RulingError(str(e))
    if r["advantage"] not in ADVANTAGE or not isinstance(r["modifier"], int) or abs(r["modifier"]) > MAX_MODIFIER:
        raise RulingError("bad modifier or advantage")
    if not n - MAX_MODIFIER <= r["dc"] <= n * sides + MAX_MODIFIER + 1:
        raise RulingError("target number out of range")
    if r["odds"] != odds_percent(r["dice"], r["dc"], r["modifier"], r["advantage"]):
        raise RulingError("odds must be the exact chance of the stated dice, target and modifier")
    if r["cost"] != spec["cost"]:
        raise RulingError("a desk cannot reprice a menu action")
    for e in r["entries"]:
        if e["parameter"] not in world.params:
            raise RulingError(f"unknown parameter {e['parameter']}")
        if (e["parameter"].startswith("REGENT.") or e.get("mirror") or e.get("units")) and action is not None \
                and action["action"] != "attempt":
            continue                          # Regent counters move by whole steps from the rules file
        cur = world.values[e["parameter"]]
        cap = round_div(abs(cur) * settings["max_effect_ppm"], MICRO)
        if abs(e["change"]) > cap:
            raise RulingError("effect larger than the cap")


def effect_templates(spec, params):
    """The effect list for an action, and the scale (num, den) applied to it. An action may pick its effects
    by one or more of its parameters (fund_programme by sector, change_production by good and direction) and
    scale them by another (the amount)."""
    if "effects_by" not in spec:
        return spec["effects"], 1, 1
    eb = spec["effects_by"]
    templates = eb["options"].get("|".join(params.get(p, "") for p in eb["param"]))
    if templates is None:
        return None, 1, 1
    if not eb.get("scale_by"):
        return templates, 1, 1
    amount = params.get(eb["scale_by"], "")
    n = int(amount) if amount.isdigit() else eb["per"]
    return templates, min(10, max(1, n)), eb["per"]


def resolve(actions_by_seat, world, menu, settings, turn, open_ruled=None, have_referee=False):
    """Returns rulings in fixed order (seat, slot). Open moves (ATTEMPT) take the AI referee's checked
    rulings from `open_ruled` ({"X01.3": ruling}); the rest use the rules table."""
    from .open_referee import to_ruling
    rulings = []
    spent = {}          # counters already spent this turn (a reserve pays for one strike only; Dredd C2)
    for seat in sorted(actions_by_seat):
        for a in actions_by_seat[seat]:
            if a["action"] == "attempt":
                r = to_ruling(seat, a, turn, (open_ruled or {}).get(f"{seat}.{a['slot']}"), world, have_referee)
                if r["possible"]:
                    check_ruling(r, world, menu, settings, a)
                rulings.append(r)
                continue
            spec = menu[a["action"]]
            entries = []
            possible = True
            templates, scale_num, scale_den = effect_templates(spec, a["params"])
            if templates is None:
                possible = False
            from .regent import requirement_failed, template_change
            why = requirement_failed(spec, seat, a["params"], world, spent) if possible else None
            if possible and not why:          # game 9: the map decides what a move can reach
                from .mapping import unreachable
                why = unreachable(a["action"], seat, a["target"], world)
            if possible and not why:
                from .regent import once_per_block_failed
                why = once_per_block_failed(spec, turn, world)
            if possible and not why and a["action"] == "verify_letter" and a["occ"] > 0:
                why = "one check per letter a turn"    # Dredd (2a8dcaf, 2): no buying fresh rolls on one letter
            if why:
                possible = False
            for t in (templates or []) if possible else []:
                param = t["parameter"].format(seat=seat, **a["params"])
                if param not in world.params:
                    if t.get("optional"):
                        continue
                    possible = False
                    break
                change = template_change(t, world, param, entries, scale_num, scale_den, turn)
                if t.get("receiver_cap"):     # a transfer is capped by the receiver's own size (Dredd C1)
                    rp = t["receiver_cap"]["parameter"].format(seat=seat, **a["params"])
                    cap = round_div(abs(world.values.get(rp, 0)) * t["receiver_cap"]["ppm"], MICRO)
                    change = max(-cap, min(cap, change))
                e = {"parameter": param, "change": change}
                if t.get("land_in"):
                    e["land_in"] = t["land_in"]
                if t.get("always"):
                    e["always"] = True        # paid whatever the roll (a reserve spent on a strike)
                if "add_units" in t and not param.startswith("REGENT."):
                    e["units"] = True         # a counter moved by whole steps (military reserve): not capped
                if "mirror_of" in t and not param.startswith("REGENT."):
                    e["mirror"] = True        # a transfer (land seized): the receiver's side is not capped
                if t.get("shown_as"):
                    e["shown_as"] = t["shown_as"].format(seat=seat, **a["params"])
                entries.append(e)
            if possible:
                from .mapping import extra_entries
                entries += extra_entries(a["action"], seat, a["target"], world)
            dice = spec.get("dice", "1d100")
            dc = choose_dc(dice, spec.get("base_odds", 99), 0, "none")
            from .regent import lich_modifier
            mod = 0 if spec["automatic"] else lich_modifier(a["action"], seat, a["target"], world)  # game 9
            r = {
                "seat": seat, "turn": turn, "slot": a["slot"], "action": a["action"],
                "target": a["target"], "occurrence": a["occ"], "desk": spec["desk"], "possible": possible,
                "cost": spec_of(a, menu)["cost"], "automatic": spec["automatic"],
                "dice": dice, "dc": dc, "modifier": mod, "advantage": "none",
                "odds": odds_percent(dice, dc, mod, "none"),
                "reason": "rules table" if possible else (why or "target not in this world"),
                "entries": entries if possible else [],
            }
            if spec.get("post_roll") or spec.get("keep_params"):   # moves read after the roll, or by markets (test)
                r["params"] = dict(a["params"])
            if possible:
                check_ruling(r, world, menu, settings, a)
                for e in entries:
                    if e.get("always"):
                        spent[e["parameter"]] = spent.get(e["parameter"], 0) + e["change"]
            rulings.append(r)
    return rulings
