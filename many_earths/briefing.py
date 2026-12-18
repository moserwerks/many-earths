"""What a seat is allowed to know. Visibility comes from the parameter table, not from the code path."""


def build_briefing(world, seat: str, turn: int, points: dict, last_turn: dict, inbox=None):
    own, public = {}, {}
    for pid, p in world.params.items():
        if p["owner"] == seat:
            own[pid] = world.values[pid]
        elif p["visibility"] == "public":
            public[pid] = world.values[pid]
    b = {
        "turn": turn,
        "seat": seat,
        "points": points,
        "countries": world.countries,
        "own": own,
        "world_public": public,
        "last_turn": last_turn,
        "reminder": "You may attempt anything. The menu lists common moves, not limits.",
    }
    if inbox:
        b["messages_to_you"] = inbox
    return b
