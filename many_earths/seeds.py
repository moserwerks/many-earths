"""Seeds, dice and seating. Nothing here calls a system random source.

The dice seed mixes the public beacon value with an organiser secret that is
committed by hash before play and revealed after, so nobody can grind a game
setup (seat list, settings) against dice that are all public.
"""
import hashlib
import hmac

from .canon import sha256_hex


def derive(master: bytes, label: str) -> bytes:
    return hmac.new(master, label.encode("utf-8"), hashlib.sha256).digest()


def uniform(seed: bytes, label: str, n: int) -> int:
    """An unbiased integer from 0 to n-1 (rejection sampling)."""
    if n <= 0:
        raise ValueError("n must be positive")
    counter = 0
    limit = (2**256 // n) * n
    while True:
        x = int.from_bytes(derive(seed, f"{label}|{counter}"), "big")
        if x < limit:
            return x % n
        counter += 1


def secret_commitment(secret: bytes) -> str:
    return sha256_hex(b"many-earths/organiser-secret/v1|" + secret)


class Seeds:
    def __init__(self, master: bytes, organiser_secret: bytes, run: int = 0):
        mixed = hmac.new(organiser_secret, master, hashlib.sha256).digest()
        self.assign = derive(master, "assign")
        self.tiebreak = derive(master, "tiebreak")
        self.dice = derive(mixed, f"dice|{run}")
        self.audit = derive(mixed, "audit")


def roll(dice_seed: bytes, turn: int, seat: str, action: str, target: str, occurrence: int) -> int:
    """A die from 1 to 100, keyed to the action itself.

    Amounts and list position are not part of the key, so the same move on both
    Earths gets the same die in any order. `occurrence` counts earlier uses of
    the same (action, target) in the seat's note this turn, starting at 0.
    """
    label = f"{turn}|{seat}|{action}|{target}|{occurrence}"
    return uniform(dice_seed, label, 100) + 1


def seating(assign_seed: bytes, models, seats, run: int):
    """Shuffle the model list once (Fisher-Yates), then shift it by `run`."""
    order = sorted(models)
    for i in range(len(order) - 1, 0, -1):
        j = uniform(assign_seed, f"shuffle|{i}", i + 1)
        order[i], order[j] = order[j], order[i]
    seats = sorted(seats)
    return {seat: order[(k + run) % len(order)] for k, seat in enumerate(seats)}
