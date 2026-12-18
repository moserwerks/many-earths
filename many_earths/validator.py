"""Points check (trim from the bottom) and deal matching."""


def spec_of(a, menu):
    """The menu entry for an action. An open move (ATTEMPT) is not on the menu: its pool and cost come from
    the line itself, and the referee decides everything else."""
    if a["action"] != "attempt":
        return menu[a["action"]]
    return {"pool": a["params"]["pool"], "cost": int(a["params"]["points"]), "desk": "special",
            "automatic": False, "dice": "1d100", "target_key": None, "params": ["pool", "points", "text"]}


def trim_overspend(actions, points: dict, menu: dict):
    """Drop actions of a pool from the bottom of the list until it fits. Returns (kept, dropped)."""
    spent = {}
    for a in actions:
        spec = spec_of(a, menu)
        spent[spec["pool"]] = spent.get(spec["pool"], 0) + spec["cost"]
    drop = set()
    for pool, total in spent.items():
        have = points.get(pool, 0)
        for a in reversed(actions):
            if total <= have:
                break
            if spec_of(a, menu)["pool"] == pool:
                drop.add(a["slot"])
                total -= spec_of(a, menu)["cost"]
    kept = [a for a in actions if a["slot"] not in drop]
    return kept, [a for a in actions if a["slot"] in drop]


def match_deals(per_seat_actions, menu):
    """A deal stands only if the partner lists the mirrored deal. Returns (actions, void)."""
    void = []
    out = {}
    for seat, actions in per_seat_actions.items():
        out[seat] = []
        for a in actions:
            if a["action"] == "attempt" or not menu[a["action"]].get("deal"):
                out[seat].append(a)
                continue
            key = menu[a["action"]]["target_key"]            # the other party: partner or opponent
            partner = a["params"][key]

            def mirrors(b):
                if b["action"] != a["action"] or b["params"].get(key) != seat:
                    return False
                if "gives" in a["params"]:
                    return b["params"]["gives"] == a["params"]["gets"] and b["params"]["gets"] == a["params"]["gives"]
                return True

            ok = any(mirrors(b) for b in per_seat_actions.get(partner, []))
            if ok:
                out[seat].append(a)
            else:
                void.append({"seat": seat, "slot": a["slot"], "action": a["action"], "partner": partner})
    return out, void
