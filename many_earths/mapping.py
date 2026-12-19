"""A simple map (test branch, game 9; Todd, Dec 19). Off by default.

Each country has a coast or not, a list of the countries it borders, and may sit on oil. The map is in the
manifest, so replay rebuilds it, and every seat sees it (a plain text screen). With it on:
  <C>.sea_access   public, 1 or 0. Coastal countries start with 1. A landlocked country gets it by a port lease
                   (a deal with a neighbour) or by seizing land from a coastal neighbour.
  Armies reach a neighbour, or any country when both sides have sea access. A blockade needs sea access on both
  sides. A trade deal needs a shared border or sea access on both sides. These are rules, so they are checked
  when the move is ruled, and a move that can't reach is impossible (no dice, no cost spent).
"""
REACH_ARMY = ("deploy_forces", "military_operation", "seize_territory", "mobilised_operation", "mobilised_seizure")
SEIZE = ("seize_territory", "mobilised_seizure")
PORT_LEASE = {"pool": "economic", "cost": 2, "desk": "trade", "automatic": True, "target_key": "partner",
              "params": ["partner"], "deal": True, "effects": [{"parameter": "{seat}.sea_access", "add_units": 1}],
              "about": "lease a port from a neighbour (both sides write it): the landlocked side gains sea access"}


def map_spec(m, countries):
    """The map, checked: {"countries": {code: {"coast": bool, "borders": [codes], "oil": bool}}}."""
    if not isinstance(m, dict) or set(m) != {"countries"} or not isinstance(m["countries"], dict):
        raise ValueError('map is {"countries": {code: {"coast", "borders", "oil"}}}')
    cs = m["countries"]
    if sorted(cs) != sorted(countries):
        raise ValueError("the map must list every country seat once")
    out = {}
    for c in sorted(cs):
        row = cs[c]
        if not isinstance(row, dict) or set(row) != {"coast", "borders", "oil"}:
            raise ValueError(f"map {c}: coast, borders and oil")
        if not isinstance(row["coast"], bool) or not isinstance(row["oil"], bool):
            raise ValueError(f"map {c}: coast and oil are true or false")
        b = row["borders"]
        if not isinstance(b, list) or len(set(b)) != len(b) or c in b or any(x not in cs for x in b):
            raise ValueError(f"map {c}: borders are other countries, each once")
        out[c] = {"coast": row["coast"], "borders": sorted(b), "oil": row["oil"]}
    for c, row in out.items():
        for x in row["borders"]:
            if c not in out[x]["borders"]:
                raise ValueError(f"map: {c} borders {x}, so {x} must border {c}")
    return {"countries": out}


def add_params(world, m):
    world.map = m
    for c, row in m["countries"].items():
        k = f"{c}.sea_access"
        world.params[k] = {"owner": c, "id": "sea_access", "group": "map", "unit": "yes 1 / no 0",
                           "baseline": 1_000_000 if row["coast"] else 0, "min": 0, "max": 1_000_000,
                           "visibility": "public", "source": "generated"}
        world.values[k] = world.params[k]["baseline"]


def _sea(world, c):
    return world.values.get(f"{c}.sea_access", 0) > 0


def unreachable(action, seat, target, world):
    """Why a move can't reach its target on the map, or None."""
    m = getattr(world, "map", None)
    if not m or seat not in m["countries"] or target not in m["countries"]:
        return None
    nb = target in m["countries"][seat]["borders"]
    if action in REACH_ARMY and not nb and not (_sea(world, seat) and _sea(world, target)):
        return "out of reach: no shared border, and no sea route (both sides need sea access)"
    if action == "blockade" and not (_sea(world, seat) and _sea(world, target)):
        return "a blockade needs sea access on both sides"
    if action == "trade_deal" and not nb and not (_sea(world, seat) and _sea(world, target)):
        return "no trade route: a shared border, or sea access on both sides (a port lease gives sea access)"
    if action == "port_lease" and not nb:
        return "a port lease is made with a neighbour"
    if action == "port_lease" and not (m["countries"][seat]["coast"] or m["countries"][target]["coast"]):
        return "a port lease needs a coast on one side"          # Dredd (14796b8): two landlocked neighbours can't
    return None


def extra_entries(action, seat, target, world):
    """Seizing land from a coastal neighbour opens the sea to a landlocked country."""
    m = getattr(world, "map", None)
    if (m and action in SEIZE and seat in m["countries"] and target in m["countries"]
            and not _sea(world, seat) and m["countries"][target]["coast"]):
        return [{"parameter": f"{seat}.sea_access", "change": 1_000_000, "units": True}]
    return []


def screen(world, seat):
    """The map as a seat sees it: plain words, the same facts for everyone."""
    m = world.map["countries"]
    rows = {c: {"coast": m[c]["coast"], "sea_access": _sea(world, c), "borders": m[c]["borders"], "oil": m[c]["oil"]}
            for c in sorted(m)}
    me = rows.get(seat)
    lines = []
    coastal = [c for c in (me or {}).get("borders", []) if m[c]["coast"]]
    example = coastal[0] if coastal else "X02"
    if me:
        lines.append(f"You border {', '.join(me['borders']) or 'no one'}. You "
                     + ("have a coast." if me["coast"] else "have no coast.")
                     + (" You can ship by sea." if me["sea_access"] else " You cannot ship by sea: lease a port "
                        f"from a coastal neighbour (ACTION port_lease partner={example}, both sides) or take coastal land."))
        lines.append("Armies reach a neighbour, or any country when both sides can ship by sea. A blockade needs "
                     "both sides to ship by sea. Trade needs a border or both sides shipping by sea.")
    return {"you": lines, "countries": rows}
