"""Stub referee: odds and effect templates come from the rules, not from a model.

A desk sets odds. Effect sizes come from the action menu (a template, in parts
per million of the target's value) and code caps every change. The real
referee service (M8) must return the same Ruling shape.
"""
from .canon import MICRO, round_div
from .world import split_id


class RulingError(Exception):
    pass


def check_ruling(r: dict, world, menu: dict, settings: dict):
    spec = menu[r["action"]]
    if not 1 <= r["odds"] <= 99:
        raise RulingError("odds must be 1 to 99")
    if r["cost"] != spec["cost"]:
        raise RulingError("a desk cannot reprice a menu action")
    for e in r["entries"]:
        if e["parameter"] not in world.params:
            raise RulingError(f"unknown parameter {e['parameter']}")
        cur = world.values[e["parameter"]]
        cap = round_div(abs(cur) * settings["max_effect_ppm"], MICRO)
        if abs(e["change"]) > cap:
            raise RulingError("effect larger than the cap")


def resolve(actions_by_seat, world, menu, settings, turn):
    """Returns rulings in fixed order (seat, slot)."""
    rulings = []
    for seat in sorted(actions_by_seat):
        for a in actions_by_seat[seat]:
            spec = menu[a["action"]]
            entries = []
            possible = True
            for t in spec["effects"]:
                param = t["parameter"].format(seat=seat, **a["params"])
                if param not in world.params:
                    if t.get("optional"):
                        continue
                    possible = False
                    break
                change = round_div(world.values[param] * t["ratio_ppm"], MICRO)
                entries.append({"parameter": param, "change": change})
            r = {
                "seat": seat, "turn": turn, "slot": a["slot"], "action": a["action"],
                "target": a["target"], "occurrence": a["occ"], "desk": spec["desk"], "possible": possible,
                "cost": spec["cost"], "automatic": spec["automatic"],
                "odds": spec.get("base_odds", 99),
                "reason": "rules table" if possible else "target not in this world",
                "entries": entries if possible else [],
            }
            if possible:
                check_ruling(r, world, menu, settings)
            rulings.append(r)
    return rulings
