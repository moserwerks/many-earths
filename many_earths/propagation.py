"""Spread changes through the causal graph. Pure integer arithmetic, no models.

A delayed effect is written to the ledger as a `scheduled` entry when it is
queued, and lands later as a `change` entry that keeps propagating from the
depth where it was queued.
"""
from .canon import MICRO, round_div
from .world import WORLD, split_id


class Link:
    def __init__(self, d):
        self.src, self.dst = d["from"], d["to"]
        self.strength = d["strength_ppm"]
        self.delay = d["delay"]
        self.scope = d["scope"]


class Graph:
    def __init__(self, links):
        self.by_src = {}
        for d in links:
            self.by_src.setdefault(d["from"], []).append(Link(d))

    def links_from(self, pid):
        return self.by_src.get(pid, [])


def targets(link, param, world):
    owner, _ = split_id(param)
    if link.scope == "same":
        names = [f"{owner}.{link.dst}"]
    elif link.scope == "world":
        names = [f"{WORLD}.{link.dst}"]
    elif link.scope == "all":
        names = [f"{c}.{link.dst}" for c in world.countries]
    else:
        raise ValueError(f"unknown scope {link.scope}")
    return [n for n in names if n in world.params]


def ratio_ppm(change: int, before: int) -> int:
    """The change as parts per million of the value it changed. Zero when the value is zero."""
    if before == 0:
        return 0
    return round_div(change * MICRO, abs(before))


def propagate(seeds, snapshot, world, graph, turn, new_entry, queue, settings):
    """seeds: list of (entry dict, depth). `snapshot` holds the values at the start of the turn.

    Creates entries through new_entry(**fields) in a fixed order and returns them. Delayed
    effects are appended to `queue`.
    """
    out = []
    frontier = list(seeds)
    max_depth, floor = settings["max_depth"], settings["floor_ppm"]
    while frontier:
        entry, depth = frontier.pop(0)
        if depth >= max_depth:
            continue
        _, pid = split_id(entry["parameter"])
        ratio = ratio_ppm(entry["change"], snapshot[entry["parameter"]])
        if ratio == 0:
            continue
        for link in graph.links_from(pid):
            for target in targets(link, entry["parameter"], world):
                base = snapshot[target]
                change = round_div(base * ratio * link.strength, MICRO * MICRO)
                if base == 0 or abs(change) * MICRO < floor * abs(base):
                    continue
                if link.delay:
                    sched = new_entry(kind="scheduled", parameter=target, change=change,
                                      cause_type="propagation", caused_by=entry["entry"],
                                      actor=entry["actor"], roll=None, land_turn=turn + link.delay)
                    out.append(sched)
                    queue.append({"land_turn": turn + link.delay, "scheduled": sched["entry"],
                                  "parameter": target, "change": change,
                                  "actor": entry["actor"], "depth": depth + 1})
                else:
                    e = new_entry(kind="change", parameter=target, change=change,
                                  cause_type="propagation", caused_by=entry["entry"],
                                  actor=entry["actor"], roll=None, land_turn=None)
                    out.append(e)
                    frontier.append((e, depth + 1))
    return out
