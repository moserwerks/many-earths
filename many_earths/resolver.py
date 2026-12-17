"""Odds plus a die gives an outcome. Bands are draft values (see the mechanics)."""
from .canon import round_div

# (numerator, denominator) of the intended effect
STRONG, FULL, HALF, NONE = (3, 2), (1, 1), (1, 2), (0, 1)


def outcome(ruling: dict, die: int):
    """Returns (label, (num, den))."""
    if ruling["automatic"]:
        return "automatic", FULL
    odds = ruling["odds"]
    if die <= odds // 5:
        return "strong", STRONG
    if die <= odds:
        return "success", FULL
    if die <= odds + 10:
        return "partial", HALF
    return "failure", NONE


def scaled(change: int, scale) -> int:
    return round_div(change * scale[0], scale[1])
