"""Load the rules files (data, not code) and fingerprint them."""
import json
from pathlib import Path

from .canon import hash_record

RULES_DIR = Path(__file__).parent / "rules"


def load_rules():
    def j(name):
        return json.loads((RULES_DIR / name).read_text(encoding="utf-8"))

    rules = {
        "settings": j("settings.json"),
        "points": j("points.json"),
        "menu": j("action_menu.json"),
        "graph": j("causal_graph.json"),
        "drift": j("drift.json"),
    }
    rules["digest"] = hash_record({k: v for k, v in rules.items()})
    return rules
