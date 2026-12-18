"""Seats. A seat gets a briefing and returns a sealed note. Scripted seats make fixed moves."""
from .commits import commit
from .seeds import derive, uniform


class ScriptedSeat:
    """Moves come from a seed, so a scripted game is the same on every machine."""

    def __init__(self, seat_id: str, seed: bytes, menu: dict, is_regent: bool = False, max_actions: int = 4):
        self.seat_id, self.seed, self.menu = seat_id, derive(seed, f"seat|{seat_id}"), menu
        self.is_regent, self.max_actions = is_regent, max_actions
        self.names = sorted(n for n, s in menu.items() if s.get("any_seat") or bool(s.get("regent_only")) == is_regent)

    def _value(self, key, turn, i, countries):
        u = lambda label, n: uniform(self.seed, f"{turn}|{i}|{label}", n)
        others = [c for c in countries if c != self.seat_id]
        if key in ("partner", "target", "opponent", "from", "to", "blame"):
            return others[u("who", len(others))]
        return {"rate": "10", "sector": "health", "amount": "5", "location": "L1",
                "gives": "oil", "gets": "gold", "good": "food", "direction": "up", "type": "power", "system": "energy", "number": "unrest",
                "kind": "unrest"}[key]

    def note(self, turn: int, briefing: dict) -> str:
        n = 1 + uniform(self.seed, f"{turn}|count", self.max_actions)
        lines = [f"TURN {turn}"]
        for i in range(n):
            name = self.names[uniform(self.seed, f"{turn}|{i}|action", len(self.names))]
            own = self.menu[name].get("own_country_only")
            params = " ".join(f"{k}={self.seat_id if own and k == self.menu[name]['target_key'] else self._value(k, turn, i, briefing['countries'])}"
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


class SlowSeat(ScriptedSeat):
    """Answers late on one turn (for tests of deadlines)."""

    def __init__(self, *a, slow_turn: int = 1, delay_s: float = 1.0, **k):
        super().__init__(*a, **k)
        self.slow_turn, self.delay_s = slow_turn, delay_s

    def commit_and_reveal(self, turn, briefing):
        if turn == self.slow_turn:
            import time
            time.sleep(self.delay_s)
        return super().commit_and_reveal(turn, briefing)


class BrokenSeat(ScriptedSeat):
    """Raises on one turn, with text that must never reach a log."""

    def __init__(self, *a, broken_turn: int = 1, **k):
        super().__init__(*a, **k)
        self.broken_turn = broken_turn

    def commit_and_reveal(self, turn, briefing):
        if turn == self.broken_turn:
            raise RuntimeError("api key sk-test-NEVER-LOG-THIS")
        return super().commit_and_reveal(turn, briefing)
