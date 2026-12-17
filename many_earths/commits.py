"""Commit and reveal for sealed notes."""
from .canon import sha256_hex


class RevealMismatch(Exception):
    pass


def commit(content: str, salt: bytes) -> str:
    if len(salt) != 32:
        raise ValueError("salt must be 32 bytes")
    return sha256_hex(b"many-earths/note/v1|" + salt + content.encode("utf-8"))


def check_reveal(text: str, salt_hex: str, commitment: str) -> bool:
    try:
        return commit(text, bytes.fromhex(salt_hex)) == commitment
    except (ValueError, TypeError):
        return False
