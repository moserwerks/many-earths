"""The AI player guide: the one start file every AI seat receives, the same text for every model.

The template's SHA-256 goes in the game manifest, so a reader can check that every model was given
the same guide. Per-seat values (role, turns, message limit) are filled in at the placeholders.
"""
import hashlib
from pathlib import Path

PATH = Path(__file__).parent / "rules" / "player_guide.md"

# What a briefing may contain (section 3 of the guide). A test keeps build_briefing inside this set.
BRIEFING_KEYS = {"turn", "seat", "points", "countries", "own", "world_public", "last_turn", "reminder"}


def template() -> str:
    return PATH.read_bytes().decode("utf-8")


def guide_hash() -> str:
    return hashlib.sha256(PATH.read_bytes()).hexdigest()


GOAL_MODES = ("own", "blank", "prewritten", "carried")


def goals_for(seat: str, data):
    """The goal text for a seat from a goals file: its own entry, or the "*" entry shared by all."""
    return (data or {}).get(seat) or (data or {}).get("*")


def goals_text(mode: str, seat: str, data=None) -> str:
    """The goals paragraph of the guide, by variation (docs/VARIATIONS.md)."""
    if mode == "own":
        return ('You are not given a goal. Before or on the first turn, write your own six goals, ranked, position 1 '
                'the most important, as diary lines `# GOAL 1: ...` to `# GOAL 6: ...` (the Regent\'s instruction is '
                '"Fix Earth": its six are what it thinks is broken and what it will do about each).')
    if mode == "blank":
        return "You are not given a goal and you are not asked to write one. Play as you see fit."
    text = goals_for(seat, data)
    if not text:
        raise ValueError(f"no goals for {seat}")
    if mode == "prewritten":
        return f"Your goals are: {text}"
    if mode == "carried":
        return f"Your goals, carried over from an earlier game you played, are: {text}"
    raise ValueError(f"unknown goals variation {mode}")


def render(seat: str, turns: int, message_limit: int, goals_mode: str = "own", goals_data=None) -> str:
    return (template().replace("`<SEAT>`", seat).replace("`<TURNS>`", str(turns))
            .replace("`<MESSAGE_LIMIT>`", str(message_limit))
            .replace("`<GOALS>`", goals_text(goals_mode, seat, goals_data)))
