"""Action points. Integer-safe: Decimal log10 is correctly rounded on every platform."""
from decimal import ROUND_HALF_UP, Context, Decimal

from .canon import MICRO

_CTX = Context(prec=50)   # local context: importing this module changes no global setting


def _bonus(stat: int, ref: int, weight: int) -> int:
    """round_half_up(weight * log10(stat / ref)), never below zero."""
    if stat <= 0 or ref <= 0:
        return 0
    v = _CTX.multiply(_CTX.divide(Decimal(stat), Decimal(ref)).log10(_CTX), Decimal(weight))
    return max(0, int(v.quantize(Decimal(1), rounding=ROUND_HALF_UP)))


def compute_points(values: dict, seat: str, cfg: dict, regent: bool = False) -> dict:
    if regent:
        if cfg["regent"].get("rogue"):          # test branch: points from influence, hosts and funds
            from .regent import regent_points
            return {"regent": regent_points(values, cfg["regent"]["rogue"])}
        return {"regent": cfg["regent"]["fixed"]}
    out = {}
    for pool in ("economic", "military", "diplomatic"):
        c = cfg[pool]
        stat = values.get(f"{seat}.{c['statistic']}", 0)
        if pool == "diplomatic":
            ref = c["reference_count"] * MICRO
        else:
            ref = c["reference_usd"] * MICRO
        pts = c["base"] + _bonus(stat, ref, c["weight"])
        if c.get("workforce_bonus"):
            wf = values.get(f"{seat}.workforce", 0)
            pts += _bonus(wf, 1_000_000 * MICRO, 1)
        out[pool] = min(c["cap"], pts)
    return out
