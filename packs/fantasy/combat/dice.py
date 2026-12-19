"""Keyed dice for the fantasy pack. Every die comes from the fight's seed and a label naming the round, the
actor and the purpose, so a replay rolls the same numbers and nobody (the referee included) can choose one.

Dice text: terms joined by + or -, each a number or NdM, for example "1d20+5", "2d6-1", "1d8+1d6+3".
"""
import re

from many_earths.seeds import uniform

_TERM = re.compile(r"([+-]?)\s*(\d+d\d+|\d+)")
MAX_DICE = 40
MAX_SIDES = 100


class DiceError(ValueError):
    pass


def parse(text: str):
    """'2d6-1' -> [(+1, 2, 6), (-1, 1, 0)]: (sign, count, sides); sides 0 means a plain number."""
    if not isinstance(text, (str, int)):
        raise DiceError("dice must be text like 1d20+5")
    s = str(text).replace(" ", "").lower()
    if not s:
        raise DiceError("empty dice")
    pos, terms = 0, []
    while pos < len(s):
        m = _TERM.match(s, pos)
        if not m or (pos > 0 and not m.group(1)):
            raise DiceError(f"cannot read dice {text!r}")
        sign = -1 if m.group(1) == "-" else 1
        body = m.group(2)
        if "d" in body:
            n, sides = (int(x) for x in body.split("d"))
            if not (1 <= n <= MAX_DICE) or not (2 <= sides <= MAX_SIDES):
                raise DiceError(f"dice out of range in {text!r}")
            terms.append((sign, n, sides))
        else:
            terms.append((sign, int(body), 0))
        pos = m.end()
    return terms


def roll(seed: bytes, label: str, text: str) -> dict:
    """Roll dice text under a label. Returns the total, each die, and the first d20 (for natural 1s and 20s)."""
    total, faces, first_d20 = 0, [], None
    for t, (sign, n, sides) in enumerate(parse(text)):
        if sides == 0:
            total += sign * n
            continue
        for i in range(n):
            face = uniform(seed, f"{label}|{t}|{i}", sides) + 1
            faces.append(face)
            total += sign * face
            if sides == 20 and first_d20 is None:
                first_d20 = face
    return {"dice": str(text), "total": total, "faces": faces, "natural": first_d20}
