"""Append-only, hash-chained ledger."""
import json

from .canon import canonical, hash_record

GENESIS = "0" * 64
FIELDS = (
    "entry", "turn", "kind", "parameter", "change", "cause_type",
    "caused_by", "actor", "roll", "land_turn",
)


class LedgerError(Exception):
    pass


def entry_hash(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hash_record(body)


class Ledger:
    def __init__(self):
        self.entries = []

    @property
    def head(self) -> str:
        return self.entries[-1]["hash"] if self.entries else GENESIS

    @property
    def next_id(self) -> int:
        return len(self.entries) + 1

    def append(self, entry: dict) -> dict:
        if entry["entry"] != self.next_id:
            raise LedgerError(f"entry id {entry['entry']} out of order, expected {self.next_id}")
        e = dict(entry)
        e["prev_hash"] = self.head
        e["hash"] = entry_hash(e)
        self.entries.append(e)
        return e

    def dumps(self) -> str:
        return "".join(canonical(e).decode("ascii") + "\n" for e in self.entries)


def verify_chain(entries) -> str:
    """Check ids, links and hashes. Returns the head hash."""
    prev = GENESIS
    for i, e in enumerate(entries, start=1):
        if e["entry"] != i:
            raise LedgerError(f"entry {i}: id is {e['entry']}")
        if e["prev_hash"] != prev:
            raise LedgerError(f"entry {i}: broken link")
        if e["hash"] != entry_hash(e):
            raise LedgerError(f"entry {i}: hash does not match content")
        prev = e["hash"]
    return prev


def loads(text: str):
    return [json.loads(line) for line in text.splitlines() if line.strip()]
