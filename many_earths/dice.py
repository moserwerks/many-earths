"""Dice: real dice of different sizes, rolled by code from the seed.

A ruling names the dice ("1d100", "3d6", "1d20"...), a target number (dc), a modifier
and advantage or disadvantage (roll twice, keep the better or worse). The referee states
these before the roll and code does the rolling, so no model can fudge a result. The
chance of success is computed exactly from them and published as the odds.

Scale of randomness: one big die is swingy, several small dice pull results to the
middle (a bell curve), a small die gives lumpy, coarse results.

Natural extremes (single die of 20 or more faces): the top s//20 faces are a critical
(d20: a natural 20, d100: 96 to 100) and the bottom s//20 faces are a fumble.
"""
from functools import lru_cache

from .seeds import uniform

ALLOWED_SIDES = (4, 6, 8, 10, 12, 20, 100)
MAX_DICE = 4
ADVANTAGE = ("none", "advantage", "disadvantage")
MAX_MODIFIER = 20


def parse_spec(spec: str):
    n_s, sep, s_s = spec.partition("d")
    if not sep or not n_s.isdigit() or not s_s.isdigit():
        raise ValueError(f"bad dice spec {spec!r}")
    n, s = int(n_s), int(s_s)
    if not 1 <= n <= MAX_DICE or s not in ALLOWED_SIDES:
        raise ValueError(f"dice spec {spec!r} not allowed")
    return n, s


def crit_faces(n: int, s: int) -> int:
    return s // 20 if n == 1 else 0


def dice_range(n: int, s: int) -> int:
    return n * s - n


def roll_raw(dice_seed: bytes, turn: int, seat: str, action: str, target: str, occurrence: int,
             spec: str, advantage: str = "none"):
    """Roll the dice for one action. Returns (kept total, [totals rolled]).

    Keyed to the action itself (seat, turn, action type, main target, repeat count). Amounts and
    list position are not part of the key.
    """
    n, s = parse_spec(spec)
    base = f"{turn}|{seat}|{action}|{target}|{occurrence}"
    sides = ["a"] if advantage == "none" else ["a", "b"]
    totals = [sum(uniform(dice_seed, f"{base}|{side}|{i}", s) + 1 for i in range(n)) for side in sides]
    if advantage == "advantage":
        return max(totals), totals
    if advantage == "disadvantage":
        return min(totals), totals
    return totals[0], totals


@lru_cache(maxsize=None)
def distribution(n: int, s: int):
    """Exact count of each total over all s**n outcomes, as a tuple of (total, count)."""
    dist = {0: 1}
    for _ in range(n):
        nxt = {}
        for t, c in dist.items():
            for f in range(1, s + 1):
                nxt[t + f] = nxt.get(t + f, 0) + c
        dist = nxt
    return tuple(sorted(dist.items()))


def tail_ppm(n: int, s: int, raw: int) -> int:
    """Chance a single roll of the dice is at least `raw`, in parts per million."""
    whole = s ** n
    hit = sum(c for t, c in distribution(n, s) if t >= raw)
    return hit * 1_000_000 // whole


def classify(raw: int, spec: str, dc: int, modifier: int) -> str:
    """strong, success, partial or failure.

    A natural critical or fumble decides first. Otherwise the roll plus the modifier meets the
    target number or not. A success in the top fifth of the chance of succeeding is strong. A miss
    inside the 10 points of chance just below the target is a partial (a near miss).
    """
    n, s = parse_spec(spec)
    cf = crit_faces(n, s)
    if cf and raw > s - cf:
        return "strong"                      # natural critical
    if cf and raw <= cf:
        return "failure"                     # natural fumble
    need = dc - modifier                     # the lowest roll that succeeds
    p_success = tail_ppm(n, s, need)
    if raw >= need:
        return "strong" if tail_ppm(n, s, raw) * 5 <= p_success else "success"
    return "partial" if tail_ppm(n, s, raw) <= p_success + 100_000 else "failure"


@lru_cache(maxsize=None)
def odds_ppm(spec: str, dc: int, modifier: int, advantage: str) -> int:
    """Exact chance of success (strong or full), in parts per million, rounded down."""
    n, s = parse_spec(spec)
    dist = distribution(n, s)
    whole = s ** n
    wins = 0
    if advantage == "none":
        for raw, c in dist:
            if classify(raw, spec, dc, modifier) in ("strong", "success"):
                wins += c
        return wins * 1_000_000 // whole
    for ra, ca in dist:
        for rb, cb in dist:
            kept = max(ra, rb) if advantage == "advantage" else min(ra, rb)
            if classify(kept, spec, dc, modifier) in ("strong", "success"):
                wins += ca * cb
    return wins * 1_000_000 // (whole * whole)


def odds_percent(spec: str, dc: int, modifier: int, advantage: str) -> int:
    """The published odds: a whole percent from 1 to 99."""
    ppm = odds_ppm(spec, dc, modifier, advantage)
    return min(99, max(1, (ppm + 5000) // 10000))


@lru_cache(maxsize=None)
def choose_dc(spec: str, target_odds: int, modifier: int = 0, advantage: str = "none") -> int:
    """The target number whose exact odds come closest to target_odds (lower number on a tie)."""
    n, s = parse_spec(spec)
    best = None
    for dc in range(n, n * s + 2):
        gap = abs(odds_percent(spec, dc, modifier, advantage) - target_odds)
        if best is None or gap < best[0]:
            best = (gap, dc)
    return best[1]
