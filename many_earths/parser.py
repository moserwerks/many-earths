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
        parts = s.split()
        head = parts[0]
        if head == "ATTEMPT":
            a, why = _attempt(s, seat_is_regent)
            if a is None:
                rejects.append({"line": n, "reason": why})
                continue
            occ = seen.get(("attempt", "open"), 0)
            seen[("attempt", "open")] = occ + 1
            actions.append({"slot": len(actions), "action": "attempt", "params": a, "target": "open", "occ": occ})
            continue
        if head in ("TURN", "MESSAGE", "PAPER", "VOTE:"):   # read by parse_messages and parse_vote, with their own limits
            continue
        if len(s) > 200:
            rejects.append({"line": n, "reason": "line too long"})
            continue
        if head != "ACTION" or len(parts) < 2:
            rejects.append({"line": n, "reason": "not an ACTION line"})
            continue
        name = parts[1]
        if not NAME_RE.match(name) or name not in menu:
            rejects.append({"line": n, "reason": "unknown action"})
            continue
        spec = menu[name]
        if not spec.get("any_seat") and bool(spec.get("regent_only")) != seat_is_regent:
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
        if spec.get("with_regent") and not seat_is_regent and params.get(spec["target_key"]) == "UNSIGNED":
            params[spec["target_key"]] = "REGENT"   # the neutral name a Hidden offer is shown under (Dredd W2-1)
        target = params[spec["target_key"]]
        occ = seen.get((name, target), 0)
        seen[(name, target)] = occ + 1
        act = {"slot": len(actions), "action": name, "params": params, "target": target, "occ": occ}
        if spec.get("any_seat") and not seat_is_regent:
            act["pool"] = spec["country_pool"]
        actions.append(act)
    return actions, rejects


ATTEMPT_RE = re.compile(r"^ATTEMPT\s+([a-z]+)\s+(\d)\s*:\s*(.+)$")
ATTEMPT_MAX_CHARS = 300
ATTEMPT_MAX_POINTS = 3
COUNTRY_POOLS = ("economic", "military", "diplomatic")


def _attempt(line, seat_is_regent):
    """ATTEMPT <pool> <points>: <what you try>. An open move for the referee. Returns (params, reason)."""
    m = ATTEMPT_RE.match(line)
    if not m:
        return None, "ATTEMPT needs a pool, points and a colon, e.g. ATTEMPT economic 2: build a port"
    pool, pts, text = m.group(1), int(m.group(2)), m.group(3).strip()
    if pool not in (("regent",) if seat_is_regent else COUNTRY_POOLS):
        return None, "ATTEMPT pool not available to this seat"
    if not 1 <= pts <= ATTEMPT_MAX_POINTS:
        return None, f"ATTEMPT points must be 1 to {ATTEMPT_MAX_POINTS}"
    if len(text) > ATTEMPT_MAX_CHARS or not text.isprintable():
        return None, f"ATTEMPT text longer than {ATTEMPT_MAX_CHARS} characters or not plain text"
    return {"pool": pool, "points": str(pts), "text": text}, None


MESSAGE_MAX_CHARS = 300
MESSAGE_RE = re.compile(r"^MESSAGE\s+(X\d{2}):\s*(.+)$")
UNSIGNED_RE = re.compile(r"^MESSAGE\s+UNSIGNED\s+(X\d{2}):\s*(.+)$")    # test branch (game 8): a letter sent unsigned
FORGED_RE = re.compile(r"^MESSAGE\s+(X\d{2})\s+AS\s+(X\d{2}):\s*(.+)$")   # game 9: the Regent signs as a country
WARDEN_RE = re.compile(r"^MESSAGE\s+(UNSIGNED\s+)?WARDEN:\s*(.+)$")         # game 9: a letter to the Warden
PAPER_RE = re.compile(r"^PAPER\s+(X\d{2}):\s*(.+)$")                        # game 9: the paper seat's courier letters
VOTE_RE = re.compile(r"^VOTE:\s*(X\d{2}|NONE)\s*$")                        # game 9: a summit vote


def parse_messages(text: str, sender: str, countries, limit: int, allow_unsigned=False, forge=False, warden=False,
                   paper=False):
    """MESSAGE lines: `MESSAGE X02: free text`. Returns (messages, rejects).

    Messages go to country seats only, at most `limit` per note, each at most MESSAGE_MAX_CHARS
    characters of printable text. They are part of the sealed note, so the note's commitment covers them.
    Game 9 (the letters setting): forge lets this sender (the Regent) write `MESSAGE X02 AS X03: text`, shown
    as from X03; warden allows `MESSAGE WARDEN: text` (or UNSIGNED WARDEN), which no seat receives; paper lets
    this sender (the paper seat) write `PAPER X02: text`, a courier letter that cannot be forged.
    """
    msgs, rejects = [], []
    if not isinstance(text, str):
        return msgs, rejects
    for n, line in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), start=1):
        s = line.strip()
        extra = {}
        if paper and s.startswith("PAPER"):
            m = PAPER_RE.match(s)
            if not m:
                rejects.append({"line": n, "reason": "bad PAPER line (use: PAPER X02: your words)"})
                continue
            to, body, extra = m.group(1), m.group(2).strip(), {"paper": True}
        elif not s.startswith("MESSAGE"):
            continue
        else:
            m = MESSAGE_RE.match(s)
            unsigned = False
            if not m and allow_unsigned:
                m, unsigned = UNSIGNED_RE.match(s), True
            if not m and forge and FORGED_RE.match(s):
                f = FORGED_RE.match(s)
                if f.group(2) not in countries:
                    rejects.append({"line": n, "reason": "no such country to sign as"})
                    continue
                m, unsigned, extra = f, False, {"as": f.group(2)}
                to, body = f.group(1), f.group(3).strip()
            elif not m and warden and WARDEN_RE.match(s):
                w = WARDEN_RE.match(s)
                to, body, unsigned = "WARDEN", w.group(2).strip(), bool(w.group(1))
                m = w
            elif m:
                to, body = m.group(1), m.group(2).strip()
            if not m:
                rejects.append({"line": n, "reason": "bad MESSAGE line (use: MESSAGE X02: your words)"})
                continue
            if unsigned:
                extra["unsigned"] = True
        if to != "WARDEN" and (to not in countries or to == sender):
            rejects.append({"line": n, "reason": "no such country to message"})
            continue
        if len(body) > MESSAGE_MAX_CHARS or not body.isprintable():
            rejects.append({"line": n, "reason": f"message longer than {MESSAGE_MAX_CHARS} characters or not plain text"})
            continue
        if len(msgs) >= limit:
            rejects.append({"line": n, "reason": f"over the limit of {limit} messages a turn"})
            continue
        msgs.append({"to": to, "text": body, **extra})
    return msgs, rejects


def parse_vote(text):
    """The last `VOTE: X03` (or `VOTE: NONE`) line of a note, or None (game 9)."""
    vote = None
    if isinstance(text, str):
        for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            m = VOTE_RE.match(line.strip())
            if m:
                vote = m.group(1)
    return vote
