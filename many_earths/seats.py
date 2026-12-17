"""Seats. A seat gets a briefing and returns a sealed note. Scripted seats make fixed moves."""
from .commits import commit
from .seeds import derive, uniform


class ScriptedSeat:
    """Moves come from a seed, so a scripted game is the same on every machine."""

    def __init__(self, seat_id: str, seed: bytes, menu: dict, is_regent: bool = False, max_actions: int = 4):
        self.seat_id, self.seed, self.menu = seat_id, derive(seed, f"seat|{seat_id}"), menu
        self.is_regent, self.max_actions = is_regent, max_actions
        self.names = sorted(n for n, s in menu.items() if bool(s.get("regent_only")) == is_regent)

    def _value(self, key, turn, i, countries):
        u = lambda label, n: uniform(self.seed, f"{turn}|{i}|{label}", n)
        others = [c for c in countries if c != self.seat_id]
        if key in ("partner", "target"):
            return others[u("who", len(others))]
        return {"rate": "10", "sector": "health", "amount": "5", "location": "L1",
                "gives": "oil", "gets": "gold"}[key]

    def note(self, turn: int, briefing: dict) -> str:
        n = 1 + uniform(self.seed, f"{turn}|count", self.max_actions)
        lines = [f"TURN {turn}"]
        for i in range(n):
            name = self.names[uniform(self.seed, f"{turn}|{i}|action", len(self.names))]
            params = " ".join(f"{k}={self._value(k, turn, i, briefing['countries'])}"
                              for k in self.menu[name]["params"])
            lines.append(f"ACTION {name} {params}")
        return "\n".join(lines) + "\n"

    def commit_and_reveal(self, turn: int, briefing: dict):
        text = self.note(turn, briefing)
        salt = derive(self.seed, f"salt|{turn}")
        return commit(text, salt), text, salt.hex()


class CheatingSeat(ScriptedSeat):
    """Reveals a different note from the one it committed to, on one turn."""

    def __init__(self, *a, cheat_turn: int = 1, **k):
        super().__init__(*a, **k)
        self.cheat_turn = cheat_turn

    def commit_and_reveal(self, turn, briefing):
        c, text, salt = super().commit_and_reveal(turn, briefing)
        if turn == self.cheat_turn:
            text = text + "# edited after sealing\n"
        return c, text, salt


class SilentSeat(ScriptedSeat):
    """Never answers on one turn (a timeout)."""

    def __init__(self, *a, silent_turn: int = 1, **k):
        super().__init__(*a, **k)
        self.silent_turn = silent_turn

    def commit_and_reveal(self, turn, briefing):
        if turn == self.silent_turn:
            return None, None, None
        return super().commit_and_reveal(turn, briefing)
