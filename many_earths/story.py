"""Seeded story cards: who, what, how and a detail for every roll, drawn from public tables by the seed.

A card is flavour, not a game fact: nothing in it changes the world or any hash. It is drawn from the master
seed (the world code), the turn, the seat, the action and the target, so the same move tells the same story on
the game Earth and its Control Earth, and anyone with the world code can redraw every card. People are kept in a
small pool per country and job, so the same person can turn up again on a later turn.
"""
import json
from pathlib import Path

from .seeds import derive, uniform

TABLES = json.loads((Path(__file__).with_name("story_tables.json")).read_text(encoding="utf-8"))
POOL = 3          # people per country and job: small, so people recur


def _pick(seed, label, items):
    return items[uniform(seed, label, len(items))]


def person(master: bytes, country: str, job: str, k: int) -> dict:
    s = derive(master, f"story|person|{country}|{job}|{k}")
    t = TABLES
    given = _pick(s, "g1", t["given_a"]) + _pick(s, "g2", t["given_b"])
    family = _pick(s, "f1", t["family_a"]) + _pick(s, "f2", t["family_b"])
    town = _pick(derive(master, f"story|town|{country}|{k}"), "t1", t["town_a"]) + \
        _pick(derive(master, f"story|town|{country}|{k}"), "t2", t["town_b"])
    return {"id": f"{country}-{job.replace(' ', '-')}-{k}", "name": f"{given} {family}",
            "age": 22 + uniform(s, "age", 50), "job": job, "country": country, "town": town}


def card(master: bytes, menu: dict, roll: dict) -> dict:
    """roll: one entry of an export's rolls list (turn, seat, action, target, outcome, ...)."""
    action, target, seat = roll["action"], roll.get("target") or "", roll["seat"]
    s = derive(master, f"story|card|{roll['turn']}|{seat}|{action}|{target}")
    desk = menu.get(action, {}).get("desk", "special")
    job = _pick(s, "job", TABLES["jobs"].get(desk, TABLES["jobs"]["special"]))
    where = target if target.startswith("X") else seat
    who = person(master, where, job, uniform(s, "who", POOL))
    how = _pick(s, "how", TABLES["how"].get(action, ["quietly"]))
    detail = _pick(s, f"detail|{roll['outcome']}", TABLES["detail"].get(roll["outcome"], ["it happens"]))
    return {"turn": roll["turn"], "seat": seat, "action": action, "target": target, "outcome": roll["outcome"],
            "who": who, "what": f"{seat} {action.replace('_', ' ')} {target}".strip(), "how": how,
            "detail": detail, "audience_only": seat == "REGENT", "kind": "seeded story card, not a game fact"}
