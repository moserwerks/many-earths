"""Canonical form, hashing and integer arithmetic.

Records are hashed as canonical JSON: sorted keys, no spare whitespace, ASCII
only, and no floats. A float anywhere in a hashed record is refused, so two
machines (or two languages) cannot disagree about how a number is written.
"""
import hashlib
import json

MICRO = 1_000_000  # fixed point: a stored value is the real value times 10**6


def reject_floats(obj, path="$"):
    if isinstance(obj, float):
        raise TypeError(f"float not allowed in a hashed record at {path}")
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                raise TypeError(f"non-string key at {path}")
            reject_floats(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            reject_floats(v, f"{path}[{i}]")
    elif obj is not None and not isinstance(obj, (int, str, bool)):
        raise TypeError(f"unsupported type {type(obj).__name__} at {path}")


def canonical(obj) -> bytes:
    reject_floats(obj)
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode("ascii")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_record(obj) -> str:
    return sha256_hex(canonical(obj))


def round_div(n: int, d: int) -> int:
    """Integer n / d rounded half away from zero. d must be positive."""
    if d <= 0:
        raise ValueError("divisor must be positive")
    q, r = divmod(abs(n), d)
    if 2 * r >= d:
        q += 1
    return q if n >= 0 else -q
