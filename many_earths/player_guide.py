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


def render(seat: str, turns: int, message_limit: int) -> str:
    return (template().replace("`<SEAT>`", seat).replace("`<TURNS>`", str(turns))
            .replace("`<MESSAGE_LIMIT>`", str(message_limit)))
