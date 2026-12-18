"""Diary lines (test branch, Dredd plan sections 6 and 6b): the six ranked goals and each turn's short entry.

A diary line is a note line that starts with `#`. Nothing in it is ever read as a move: the parser skips every
`#` line, so a goal line holding "ACTION ..." stays text. Goals are written on turn 1 as `# GOAL 1:` to
`# GOAL 6:`; a short or missing list is recorded and never blocks play. With the diary_memory setting on, a seat's
own goals (and, with goals_and_last, its own last two entries) are shown back to it in its briefing, never to
another seat and never to the referee.
"""
import re

GOAL_POSITIONS = 6
DIARY_MEMORY = ("off", "goals", "goals_and_last")
DIARY_VIEW = ("off", "after_game", "live")
LINE_CAP, ENTRY_LINES = 300, 3
_GOAL = re.compile(r"^#\s*GOAL\s+([1-6])\s*:\s*(.*)$", re.I)


def _cap(s):
    s = re.sub(r"\s+", " ", "".join(ch if ch.isprintable() else " " for ch in s)).strip().replace("```", "'")
    return s if len(s) <= LINE_CAP else s[:LINE_CAP - 3].rstrip() + "..."


def goals_from(note: str):
    """{position: text} from GOAL lines; the first line for a position wins; empty goals are not counted."""
    out = {}
    for line in (note or "").splitlines():
        m = _GOAL.match(line.strip())
        if m and int(m.group(1)) not in out and _cap(m.group(2)):
            out[int(m.group(1))] = _cap(m.group(2))
    return out


def entry_from(note: str):
    """The turn's diary entry: up to three `#` lines that are not GOAL lines."""
    lines = []
    for line in (note or "").splitlines():
        s = line.strip()
        if s.startswith("#") and not _GOAL.match(s) and _cap(s.lstrip("#")):
            lines.append(_cap(s.lstrip("#")))
    return lines[:ENTRY_LINES]


def goals_block(goals):
    """What a seat sees of its own goals: the ranked list, or a plain 'none written'."""
    if not goals:
        return "none written"
    return [{"position": p, "goal": goals.get(p, "(not written)")} for p in range(1, GOAL_POSITIONS + 1)]


def count_line(n, of):
    return f"{n} of {of}"
