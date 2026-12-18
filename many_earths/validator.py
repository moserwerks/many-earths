"""Points check (trim from the bottom) and deal matching."""


def spec_of(a, menu):
    """The menu entry for an action. An open move (ATTEMPT) is not on the menu: its pool and cost come from
    the line itself, and the referee decides everything else."""
    if a["action"] != "attempt":
        if a.get("pool"):                        # a move both kinds of seat can write (offer_service)
            return dict(menu[a["action"]], pool=a["pool"])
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


OFFER_SLOT = 1000     # an accepted offer joins the offerer's moves at this slot + its original slot


def match_deals(per_seat_actions, menu, offers=None):
    """A deal stands only if the partner lists the mirrored deal: in the same turn, or (test rules) as an
    offer the turn before. `offers` are last turn's void deals ({seat, slot, action, partner, params}).
    When a deal line accepts an offer, the offerer's line from last turn joins the offerer's moves this
    turn, so both sides happen, as if both had written it now. An offer can be accepted once.
    Returns (actions, void, accepted)."""
    void, accepted, used = [], [], set()
    out = {}
    offers = offers or []

    def mirrors(a, seat, b, b_seat):
        key = menu[a["action"]]["target_key"]
        if b["action"] != a["action"] or b["params"].get(key) != seat or a["params"].get(key) != b_seat:
            return False
        if "gives" in a["params"]:
            return b["params"]["gives"] == a["params"]["gets"] and b["params"]["gets"] == a["params"]["gives"]
        return True

    for seat, actions in per_seat_actions.items():
        out[seat] = []
        for a in actions:
            if a["action"] == "attempt" or not menu[a["action"]].get("deal"):
                out[seat].append(a)
                continue
            partner = a["params"][menu[a["action"]]["target_key"]]   # the other party: partner or opponent
            if any(mirrors(a, seat, b, partner) for b in per_seat_actions.get(partner, [])):
                out[seat].append(a)
                continue
            hit = next((i for i, o in enumerate(offers) if i not in used and o["seat"] == partner
                        and mirrors(a, seat, o, partner)), None)
            if hit is not None:
                used.add(hit)
                o = offers[hit]
                out[seat].append(a)
                accepted.append({"seat": seat, "slot": a["slot"], "action": a["action"], "partner": partner,
                                 "offer_slot": o["slot"]})
                continue
            void.append({"seat": seat, "slot": a["slot"], "action": a["action"], "partner": partner,
                         "params": dict(a["params"])})
    for e in accepted:                    # the offerer's side of each accepted offer
        o = next(x for x in offers if x["seat"] == e["partner"] and x["slot"] == e["offer_slot"])
        out.setdefault(o["seat"], []).append({"slot": OFFER_SLOT + o["slot"], "action": o["action"],
                                              "params": dict(o["params"]), "target": o["partner"],
                                              "occ": OFFER_SLOT + o["slot"],   # own roll key (Dredd T1)
                                              "offer": True})
    return out, void, accepted
