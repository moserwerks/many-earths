"""An outcome label becomes an effect scale. Bands are draft values (see the mechanics)."""
from .canon import round_div

# (numerator, denominator) of the intended effect
SCALES = {"strong": (3, 2), "success": (1, 1), "partial": (1, 2), "failure": (0, 1), "automatic": (1, 1)}


def scaled(change: int, label: str) -> int:
    n, d = SCALES[label]
    return round_div(change * n, d)
