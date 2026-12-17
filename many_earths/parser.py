"""Strict note grammar. Anything that does not fit is rejected and counts as no action.

    TURN 7
    ACTION set_tariff partner=X02 rate=10
    ACTION blockade target=X03
    # comments and blank lines are ignored

Hostile input is capped: total bytes, line count, line length, value characters.
"""
import re

VALUE_RE = re.compile(r"^[A-Za-z0-9_.:\-]{1,40}$")
NAME_RE = re.compile(r"^[a-z_]{1,40}$")


def parse_note(text: str, menu: dict, settings: dict, seat_is_regent: bool = False):
    """Returns (actions, rejects). Actions keep note order; `slot` is their position."""
    rejects = []
    if not isinstance(text, str):
        return [], [{"line": 0, "reason": "note is not text"}]
    raw = text.encode("utf-8", "replace")
    if len(raw) > settings["note_max_bytes"]:
        return [], [{"line": 0, "reason": "note too large"}]
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if len(lines) > settings["note_max_lines"]:
        return [], [{"line": 0, "reason": "too many lines"}]
    actions = []
    seen = {}
    for n, line in enumerate(lines, start=1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if len(s) > 200:
            rejects.append({"line": n, "reason": "line too long"})
            continue
        parts = s.split()
        head = parts[0]
        if head == "TURN":
            continue
        if head != "ACTION" or len(parts) < 2:
            rejects.append({"line": n, "reason": "not an ACTION line"})
            continue
        name = parts[1]
        if not NAME_RE.match(name) or name not in menu:
            rejects.append({"line": n, "reason": "unknown action"})
            continue
        spec = menu[name]
        if bool(spec.get("regent_only")) != seat_is_regent:
            rejects.append({"line": n, "reason": "action not available to this seat"})
            continue
        params, bad = {}, False
        for tok in parts[2:]:
            k, eq, v = tok.partition("=")
            if not eq or not NAME_RE.match(k) or not VALUE_RE.match(v) or k in params:
                bad = True
                break
            params[k] = v
        if bad or set(params) != set(spec["params"]):
            rejects.append({"line": n, "reason": "bad or missing parameters"})
            continue
        target = params[spec["target_key"]]
        occ = seen.get((name, target), 0)
        seen[(name, target)] = occ + 1
        actions.append({"slot": len(actions), "action": name, "params": params,
                        "target": target, "occ": occ})
    return actions, rejects
