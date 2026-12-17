"""Command line: python -m many_earths demo | replay DIR | secret"""
import argparse
import hashlib
import os
import sys

from . import engine
from .canon import MICRO

DEMO_MASTER = hashlib.sha256(b"many-earths demo master").hexdigest()
DEMO_SECRET = hashlib.sha256(b"many-earths demo organiser secret").hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="many-earths")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo", help="play Toy World with scripted seats (no keys, no cost)")
    d.add_argument("--dir", default="games/demo-001")
    d.add_argument("--countries", type=int, default=3)
    d.add_argument("--turns", type=int, default=37)
    r = sub.add_parser("replay", help="rebuild a finished game and check every hash")
    r.add_argument("dir")
    sub.add_parser("secret", help="print a fresh organiser secret (keep it private until the game ends)")
    a = ap.parse_args(argv)
    if a.cmd == "secret":
        print(os.urandom(32).hex())
        return 0
    if a.cmd == "demo":
        m = engine.make_manifest("demo-001", a.countries, a.turns, DEMO_MASTER, DEMO_SECRET)
        game, control = engine.play(a.dir, m, DEMO_SECRET)
        print(f"played {a.turns} turns, {len(game.ledger.entries)} ledger entries, head {game.ledger.head[:16]}")
        for row in engine.compare(game, control):
            print(f"  {row['parameter']}: game {row['game'] // MICRO} vs control {row['control'] // MICRO}")
        print(f"records in {a.dir}; check them with: python -m many_earths replay {a.dir}")
        return 0
    game, _ = engine.replay(a.dir)
    print(f"replay OK: every hash matches, ledger head {game.ledger.head[:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
