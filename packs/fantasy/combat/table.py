"""The combat table: tokens on a board, initiative, rounds, an action budget, keyed dice, condition clocks and a
plain-words record with a hash chain.

What it does NOT do: rules. It never decides what hits, what provokes, what a condition means or which action a
move is. The referee writes a ruling for every action, citing the SRD text it used, and the table only checks
what can be counted (whose turn it is, how many actions are left, whether a path fits the squares claimed),
rolls the dice the ruling names, applies the hit points and conditions the ruling names, and writes it down.

Every call is kept as an input, so replay(inputs) rebuilds the same record and head.
"""
import copy
import hashlib
import json

from .board import Board, BoardError, parse_square, square_name
from .dice import DiceError, parse, roll

# Only action kinds the SRD 3.5 text describes (Dredd F5: swift and immediate actions are not in it).
ACTIONS = ("standard", "move", "full", "free", "five_foot", "aoo", "delay", "none")
OFF_TURN = {"aoo", "free", "none"}
FRESH = {"standard": 1, "move": 1, "five_foot": 1, "moved": False, "stepped": False}
# Conditions the table sets from hit points and nonlethal damage (injuryAndDeath.txt). The referee does not.
AUTO = ("disabled", "dying", "dead", "staggered", "unconscious (nonlethal)")


class RulingError(ValueError):
    """A ruling the table refuses; the message says why in plain words."""


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def parse_move(line: str):
    """A seat's move line: 'MOVE Tamsin C4 D5' -> ('Tamsin', ['C4', 'D5'])."""
    parts = line.split()
    if len(parts) < 3 or parts[0].upper() != "MOVE":
        raise RulingError("a move line is: MOVE <name> <square> [<square> ...]")
    for p in parts[2:]:
        parse_square(p)
    return parts[1], [p.upper() for p in parts[2:]]


class Table:
    def __init__(self, seed: str, board_spec: dict, tokens: list):
        self.inputs = [{"call": "setup", "seed": seed, "board": board_spec, "tokens": tokens}]
        self._seed = hashlib.sha256(("fantasy|" + seed).encode("utf-8")).digest()
        self.board = Board(board_spec)
        self.tokens = {}
        for t in tokens:
            self._add_token(t)
        self.round = 0
        self.order = []
        self.turn = -1
        self.actor = None
        self.acted = set()
        self.budget = {}
        self.aoo_used = {}
        self.record = []
        self.frames = []
        self.head = "0" * 64
        setup_data = {"tokens": sorted(self.tokens),
                      # Dredd F2: a published record proves which fight it was, and which seed, without showing it
                      "seed_commit": hashlib.sha256(("fantasy-seed-commit|" + seed).encode("utf-8")).hexdigest(),
                      "setup_sha256": hashlib.sha256(_canon({"board": board_spec, "tokens": tokens}).encode("utf-8")).hexdigest()}
        self._write("setup", None, f"The fight is set at {self.board.name or 'an unnamed place'}. "
                    + "; ".join(f"{t['name']} ({t['side']}) at {self._where(t)}" for t in self.tokens.values())
                    + ".", setup_data)

    # ---- tokens and record -------------------------------------------------------------------------------------
    def _add_token(self, t: dict):
        for k in ("name", "mark", "side", "hp"):
            if k not in t:
                raise RulingError(f"a token needs {k}")
        if t["name"] in self.tokens:
            raise RulingError(f"two tokens are named {t['name']}")
        if len(t["mark"]) != 1 or t["mark"] in self.board.legend:
            raise RulingError(f"{t['name']}: the mark must be one character not used on the map")
        tok = {"name": t["name"], "mark": t["mark"], "side": t["side"], "hp": int(t["hp"]),
               "max_hp": int(t.get("max_hp", t["hp"])), "nonlethal": 0, "speed": int(t.get("speed", 6)),
               "aoo_per_round": int(t.get("aoo_per_round", 1)), "conditions": [], "pos": None,
               "sheet": t.get("sheet", {})}
        if t.get("pos"):
            c, r = parse_square(t["pos"])
            if self.board.blocks(c, r) or any(o["pos"] == [c, r] for o in self.tokens.values()):
                raise RulingError(f"{t['name']} cannot start at {t['pos']}")
            tok["pos"] = [c, r]
        self.tokens[t["name"]] = tok

    def _where(self, t) -> str:
        return square_name(*t["pos"]) if t["pos"] is not None else "off the board"

    def _write(self, kind, actor, text, data=None):
        entry = {"n": len(self.record) + 1, "round": self.round, "actor": actor, "kind": kind, "text": text,
                 "data": data or {}, "prev": self.head}
        entry["hash"] = hashlib.sha256(_canon(entry).encode("utf-8")).hexdigest()
        self.head = entry["hash"]
        self.record.append(entry)
        # A picture of the board after this entry, for the watch page. Not hashed: the record is the truth.
        self.frames.append({"n": entry["n"], "tokens": {
            k: {"mark": t["mark"], "side": t["side"], "pos": t["pos"] and list(t["pos"]), "hp": t["hp"],
                "max_hp": t["max_hp"], "nonlethal": t["nonlethal"],
                "conditions": [c["name"] for c in t["conditions"]]} for k, t in self.tokens.items()}})
        return entry

    def token(self, name) -> dict:
        if name not in self.tokens:
            raise RulingError(f"no token named {name!r}")
        return self.tokens[name]

    def current(self):
        """Whose turn it is. Kept by name, so taking the actor off the board mid-turn (Dredd F3) does not move it."""
        return self.actor

    # ---- initiative and turns ----------------------------------------------------------------------------------
    def _atomic(self, call: dict, fn, *args):
        """Record the call, then do it all or nothing: a refused call changes nothing and replays the same (Dredd F4)."""
        self.inputs.append(copy.deepcopy(call))
        saved = copy.deepcopy((self.tokens, self.budget, self.aoo_used, self.order, self.turn, self.round,
                               self.actor, self.acted))
        n_rec, head, n_fr = len(self.record), self.head, len(self.frames)
        try:
            return fn(*args)
        except (RulingError, DiceError, BoardError, KeyError, TypeError, ValueError, AttributeError) as e:
            (self.tokens, self.budget, self.aoo_used, self.order, self.turn, self.round,
             self.actor, self.acted) = saved
            del self.record[n_rec:]
            del self.frames[n_fr:]
            self.head = head
            raise RulingError(str(e)) from None

    def start(self, initiative: dict, cite: list, why: str):
        """Roll initiative: initiative maps each token name to its modifier, as the referee rules it."""
        return self._atomic({"call": "start", "initiative": initiative, "cite": cite, "why": why},
                            self._start, initiative, cite, why)

    def _start(self, initiative, cite, why):
        if self.order:
            raise RulingError("the fight has already started")
        if set(initiative) != {n for n, t in self.tokens.items() if t["pos"] is not None}:
            raise RulingError("initiative must list every token on the board, and only those")
        self._need_cite(cite, why)
        rolls = {}
        for name in sorted(initiative):
            r = roll(self._seed, f"init|{name}", f"1d20{int(initiative[name]):+d}")
            tie = roll(self._seed, f"init-tie|{name}", "1d100")["total"]
            rolls[name] = (r["total"], int(initiative[name]), tie, r)
        self.order = sorted(rolls, key=lambda n: (-rolls[n][0], -rolls[n][1], -rolls[n][2], n))
        self._write("initiative", None, "Initiative: " + ", ".join(
            f"{n} {rolls[n][0]} (rolled {rolls[n][3]['natural']}{rolls[n][1]:+d})" for n in self.order)
            + ". Ties go to the higher modifier, then a tie-break roll.",
            {"order": self.order, "cite": cite, "why": why})
        self.round = 1
        self.turn = -1
        self._next_turn()

    def _next_turn(self):
        self.turn += 1
        if self.turn >= len(self.order):
            self.turn = 0
            self.round += 1
            self.aoo_used = {}
        actor = self.actor = self.order[self.turn]
        self.acted.add(actor)
        self.budget = dict(FRESH)
        self._write("turn", actor, f"Round {self.round}, {actor}'s turn. {actor} is at "
                    f"{self._where(self.tokens[actor])}, {self._hp_text(self.tokens[actor])}.")
        expired = []
        for t in self.tokens.values():
            keep = []
            for c in t["conditions"]:
                if c.get("until_turn_of") == actor and self.round >= c.get("until_round", 10**9):
                    expired.append((t["name"], c["name"]))
                else:
                    keep.append(c)
            t["conditions"] = keep
        for who, what in expired:
            self._write("expire", actor, f"{who} is no longer {what}.", {"target": who, "condition": what})

    def end_turn(self):
        return self._atomic({"call": "end_turn"}, self._end_turn)

    def _end_turn(self):
        if not self.order:
            raise RulingError("the fight has not started")
        self._write("end", self.current(), f"{self.current()} ends the turn.")
        self._next_turn()

    def delay(self, after: str, cite: list, why: str):
        """The current actor delays and from now on acts right after `after` (SRD: Delay)."""
        return self._atomic({"call": "delay", "after": after, "cite": cite, "why": why}, self._delay, after, cite, why)

    def _delay(self, after, cite, why):
        if not self.order:
            raise RulingError("the fight has not started")
        self._need_cite(cite, why)
        actor = self.current()
        if after not in self.order or after == actor:
            raise RulingError("delay must name another token in the order")
        if self.budget != FRESH:
            raise RulingError(f"{actor} has already acted this turn, so it cannot delay")
        i = self.order.index(actor)
        last = i == len(self.order) - 1
        nxt = self.order[(i + 1) % len(self.order)]
        self.order.remove(actor)
        self.order.insert(self.order.index(after) + 1, actor)
        self._write("delay", actor, f"{actor} delays and will act after {after} from now on.",
                    {"order": list(self.order), "cite": cite, "why": why})
        self.turn = len(self.order) - 1 if last else self.order.index(nxt) - 1
        self._next_turn()

    # ---- rulings -----------------------------------------------------------------------------------------------
    @staticmethod
    def _need_cite(cite, why):
        if not isinstance(cite, list) or not cite or not all(isinstance(c, str) and c.strip() for c in cite):
            raise RulingError("every ruling cites at least one SRD rule (file and heading)")
        if not isinstance(why, str) or not why.strip():
            raise RulingError("every ruling says why in plain words")

    def _spend(self, actor, uses, off_turn):
        b = dict(self.budget)
        for u in uses:
            if u not in ACTIONS:
                raise RulingError(f"unknown action kind {u!r}; use one of {', '.join(ACTIONS)}")
            if off_turn:
                if u not in OFF_TURN:
                    raise RulingError(f"{actor} can only take an attack of opportunity or a free action outside its own turn")
                if u == "aoo":
                    if actor not in self.acted:
                        # initiativeAndAoO.txt: Flat-Footed (Dredd suggestion 6)
                        raise RulingError(f"{actor} has not had a turn yet, so it is flat-footed and cannot make "
                                          f"attacks of opportunity")
                    used = self.aoo_used.get(actor, 0)
                    if used >= self.tokens[actor]["aoo_per_round"]:
                        raise RulingError(f"{actor} has no attacks of opportunity left this round")
                continue
            if u == "full":
                if b["standard"] < 1 or b["move"] < 1:
                    raise RulingError(f"{actor} has not got a full round left")
                b["standard"] = b["move"] = 0
            elif u == "move":
                if b["move"] >= 1:
                    b["move"] -= 1
                elif b["standard"] >= 1:
                    b["standard"] -= 1  # a standard action may be taken as a move action
                else:
                    raise RulingError(f"{actor} has no move action left")
            elif u in ("standard", "five_foot"):
                if b[u] < 1:
                    raise RulingError(f"{actor} has no {u.replace('_', '-')} action left")
                b[u] -= 1
            elif u == "aoo":
                raise RulingError("an attack of opportunity happens on someone else's turn")
        return b

    def rule(self, ruling: dict):
        """Apply one referee ruling, all or nothing. See the README for the fields."""
        return self._atomic({"call": "rule", "ruling": ruling}, self._rule, ruling)

    def _rule(self, ruling: dict):
        if not self.order:
            raise RulingError("the fight has not started")
        actor = ruling.get("actor")
        tok = self.token(actor)
        uses = ruling.get("uses") or []
        if not isinstance(uses, list) or not uses:
            raise RulingError("a ruling says which actions it uses")
        self._need_cite(ruling.get("cite"), ruling.get("why"))
        off_turn = actor != self.current()
        budget = self._spend(actor, uses, off_turn)

        lines, data = [], {"uses": uses, "cite": ruling["cite"], "why": ruling["why"], "rolls": []}
        path = ruling.get("path") or []
        if path:
            if off_turn and "free" not in uses:
                raise RulingError(f"{actor} cannot move on someone else's turn")
            if tok["pos"] is None:
                raise RulingError(f"{actor} is not on the board")
            squares = [parse_square(p) for p in path]
            five = "five_foot" in uses
            if five and (budget["moved"] or self.budget["moved"]):
                raise RulingError(f"{actor} already moved this turn, so no 5-foot step")
            if not five and self.budget.get("stepped"):
                raise RulingError(f"{actor} took a 5-foot step this turn, so it cannot move any farther")
            if not five and "move" not in uses and "full" not in uses and "max_squares" not in ruling:
                raise RulingError("a path needs a move, a full-round action or a 5-foot step")
            if five:
                limit = 1
            elif "max_squares" in ruling:
                limit = int(ruling["max_squares"])
            else:
                limit = tok["speed"] * uses.count("move")
            enemies = {tuple(t["pos"]) for t in self.tokens.values()
                       if t["pos"] is not None and t["side"] != tok["side"] and t["name"] != actor}
            friends = {tuple(t["pos"]) for t in self.tokens.values()
                       if t["pos"] is not None and t["side"] == tok["side"] and t["name"] != actor}
            through = {parse_square(p) for p in ruling.get("through", [])}
            try:
                cost = self.board.path_cost(tuple(tok["pos"]), squares, frozenset(enemies - through),
                                            frozenset(friends | (enemies & through)), five_foot=five)
            except BoardError as e:
                raise RulingError(str(e))
            if cost > limit:
                raise RulingError(f"that path costs {cost} squares and {actor} has {limit}")
            frm = self._where(tok)
            tok["pos"] = list(squares[-1])
            if not five:
                budget["moved"] = True
                budget["five_foot"] = 0
            else:
                budget["moved"] = True
                budget["stepped"] = True
            lines.append(f"{actor} moves from {frm} to {path[-1].upper()} ({cost} square{'' if cost == 1 else 's'}"
                         f"{', a 5-foot step' if five else ''}).")
            data["path"] = [p.upper() for p in path]
            data["cost"] = cost

        n = len(self.record)
        # Dredd F1: every die is keyed to the whole ruling as well, so a refused ruling teaches nothing: any change
        # to it rolls new dice. And every branch is checked before anything is rolled.
        rh = hashlib.sha256(_canon(ruling).encode("utf-8")).hexdigest()[:16]
        for r in ruling.get("rolls") or []:
            if not isinstance(r, dict):
                raise RulingError("each roll is an object")
            for key in ("effects", "hit", "miss"):
                for eff in r.get(key) or []:
                    self._check_effect(eff)
            for eff in (r.get("confirm") or {}).get("hit") or []:
                self._check_effect(eff)
            for eff in (r.get("confirm") or {}).get("miss") or []:
                self._check_effect(eff)
        for eff in ruling.get("effects") or []:
            self._check_effect(eff)
        for i, r in enumerate(ruling.get("rolls") or []):
            if "dice" not in r or "for" not in r:
                raise RulingError("each roll says what it is for and which dice")
            try:
                res = roll(self._seed, f"r{self.round}|{actor}|{n}|{rh}|{i}", r["dice"])
            except DiceError as e:
                raise RulingError(str(e))
            text = f"{actor} rolls for {r['for']}: {res['dice']} = {res['total']}"
            if res["natural"] is not None:
                text += f" (natural {res['natural']})"
            branch = "effects"
            if "vs" in r:
                ok = res["total"] >= int(r["vs"])
                # Attack rolls and saving throws: a natural 1 always fails and a natural 20 always succeeds
                # (combatStatistics.txt: Attack Roll; abilitiesAndConditions.txt / combat: Saving Throws).
                if r.get("natural_1_and_20") and res["natural"] in (1, 20):
                    ok = res["natural"] == 20
                    text += f" (a natural {res['natural']} always {'succeeds' if ok else 'fails'})"
                text += f" against {int(r['vs'])}, {'success' if ok else 'failure'}"
                if "threat" in r and res["natural"] is not None and res["natural"] >= int(r["threat"]) and ok:
                    text += "; a critical threat"
                branch = "hit" if ok else "miss"
            lines.append(text + ".")
            data["rolls"].append({"for": r["for"], "dice": res["dice"], "total": res["total"],
                                  "faces": res["faces"], "natural": res["natural"], "vs": r.get("vs"),
                                  "result": None if "vs" not in r else branch})
            effects = list(r.get("effects") or []) + list(r.get(branch) or []) if branch != "effects" else \
                list(r.get("effects") or [])
            for j, eff in enumerate(effects):
                lines.append(self._apply(eff, f"r{self.round}|{actor}|{n}|{rh}|{i}|e{j}"))
            threat = branch == "hit" and "threat" in r and res["natural"] is not None \
                and res["natural"] >= int(r["threat"])
            if threat and r.get("confirm"):
                # The referee writes the confirmation roll and the extra damage before any dice are rolled
                # (combatStatistics.txt: Critical Hits). It is rolled only on a threat.
                c = r["confirm"]
                cres = roll(self._seed, f"r{self.round}|{actor}|{n}|{rh}|{i}|confirm", c["dice"])
                cok = cres["total"] >= int(c["vs"])
                if c.get("natural_1_and_20", True) and cres["natural"] in (1, 20):
                    cok = cres["natural"] == 20
                lines.append(f"Confirming the critical: {cres['dice']} = {cres['total']} (natural {cres['natural']})"
                             f" against {int(c['vs'])}, {'confirmed' if cok else 'not confirmed'}.")
                data["rolls"].append({"for": r["for"] + " (confirm critical)", "dice": cres["dice"],
                                      "total": cres["total"], "faces": cres["faces"], "natural": cres["natural"],
                                      "vs": c["vs"], "result": "hit" if cok else "miss"})
                for j, eff in enumerate(c.get("hit" if cok else "miss") or []):
                    lines.append(self._apply(eff, f"r{self.round}|{actor}|{n}|{rh}|{i}|confirm|e{j}"))
        for j, eff in enumerate(ruling.get("effects") or []):
            lines.append(self._apply(eff, f"r{self.round}|{actor}|{n}|{rh}|top|e{j}"))

        if "aoo" in uses:
            self.aoo_used[actor] = self.aoo_used.get(actor, 0) + 1
        if not off_turn:
            self.budget = budget
        if ruling.get("say"):
            lines.insert(0, str(ruling["say"]).strip())
        text = " ".join(lines) or f"{actor} acts."
        return self._write("ruling", actor, text, data)

    EFFECT_KEYS = ("hp", "nonlethal", "add", "remove", "move_to", "off_board", "note")

    def _check_effect(self, eff):
        """Refuse a malformed effect before any dice are rolled."""
        if not isinstance(eff, dict):
            raise RulingError("each effect is an object")
        self.token(eff.get("target"))
        kinds = [k for k in self.EFFECT_KEYS if k in eff]
        if len(kinds) != 1:
            raise RulingError(f"an effect does exactly one of {', '.join(self.EFFECT_KEYS)}")
        k = kinds[0]
        if k in ("hp", "nonlethal") and isinstance(eff[k], str):
            parse(eff[k])
        elif k in ("hp", "nonlethal"):
            int(eff[k])
        elif k == "move_to":
            c, r = parse_square(eff["move_to"])
            if self.board.blocks(c, r):
                raise RulingError(f"nobody can be moved into {eff['move_to']}")
        elif k == "add" and str(eff["add"]) in AUTO:
            raise RulingError(f"the table sets {eff['add']!r} itself from hit points")
        if "rounds" in eff:
            int(eff["rounds"])

    def _auto_state(self, t) -> str:
        """Set disabled, dying, dead, staggered and unconscious (nonlethal) from the numbers (injuryAndDeath.txt)."""
        hp, nl = t["hp"], t["nonlethal"]
        names = [c["name"] for c in t["conditions"]]
        want = []
        if hp <= -10:
            want = ["dead"]
        elif hp < 0:
            want = [] if "stable" in names else ["dying"]
        elif hp == 0:
            want = ["disabled"]
        elif nl == hp:
            want = ["staggered"]
        elif nl > hp:
            want = ["unconscious (nonlethal)"]
        have = [x for x in names if x in AUTO]
        if have == want:
            return ""
        t["conditions"] = [c for c in t["conditions"] if c["name"] not in AUTO
                           and not (want == ["dead"] and c["name"] == "stable")]
        t["conditions"] += [{"name": w, "source": "hit points"} for w in want]
        if not want:
            return f"{t['name']} is no longer {', '.join(have)}."
        extra = {"dying": " (unconscious, losing 1 hit point a round until stable)",
                 "dead": "", "disabled": " (one move or one standard action a turn)",
                 "staggered": " (one move or one standard action a turn)",
                 "unconscious (nonlethal)": ""}[want[0]]
        return f"{t['name']} is now {want[0]}{extra}."

    def _apply(self, eff: dict, label: str) -> str:
        target = self.token(eff.get("target"))
        name = target["name"]
        if "hp" in eff or "nonlethal" in eff:
            key = "hp" if "hp" in eff else "nonlethal"
            val = eff[key]
            amount = roll(self._seed, label, val)["total"] if isinstance(val, str) else int(val)
            if key == "hp":
                target["hp"] = min(target["max_hp"], target["hp"] + amount)
                verb = "heals" if amount > 0 else "takes"
                return (f"{name} {verb} {abs(amount)} {'hit points' if amount > 0 else 'damage'}"
                        f" ({val}); now {self._hp_text(target)}. " + self._auto_state(target)).strip()
            # written like hit points: negative is more nonlethal damage, positive is recovery
            target["nonlethal"] = max(0, target["nonlethal"] - amount)
            verb = "recovers from" if amount > 0 else "takes"
            return (f"{name} {verb} {abs(amount)} nonlethal damage ({val}); now {self._hp_text(target)}. "
                    + self._auto_state(target)).strip()
        if "add" in eff:
            cond = {"name": str(eff["add"]), "source": eff.get("source", "")}
            if "rounds" in eff:
                # lasts N rounds: it ends at the start of the current actor's turn N rounds from now
                cond["until_round"] = self.round + int(eff["rounds"])
                cond["until_turn_of"] = eff.get("until_turn_of", self.current())
            target["conditions"].append(cond)
            n_r = int(eff.get("rounds", 0))
            how_long = f" for {n_r} round{'' if n_r == 1 else 's'}" if "rounds" in eff else ""
            return f"{name} is now {cond['name']}{how_long}."
        if "remove" in eff:
            before = len(target["conditions"])
            target["conditions"] = [c for c in target["conditions"] if c["name"] != eff["remove"]]
            return f"{name} is no longer {eff['remove']}." if len(target["conditions"]) < before else \
                f"{name} was not {eff['remove']}."
        if "move_to" in eff:
            c, r = parse_square(eff["move_to"])
            if self.board.blocks(c, r) or any(t["pos"] == [c, r] for t in self.tokens.values() if t is not target):
                # Dredd F1 recheck: never refuse after a roll (that would tell the referee what the die showed).
                # Walls are refused before rolling; an occupied square only stops the push.
                return f"{name} cannot be moved into {eff['move_to'].upper()}, which is taken, and stays put."
            target["pos"] = [c, r]
            return f"{name} is moved to {eff['move_to'].upper()}."
        if eff.get("off_board"):
            target["pos"] = None
            if name in self.order:
                idx = self.order.index(name)
                self.order.remove(name)
                if idx <= self.turn:
                    self.turn -= 1
            return f"{name} is out of the fight."
        if "note" in eff:
            return f"{name}: {eff['note']}"
        raise RulingError(f"unknown effect {sorted(eff)}")

    @staticmethod
    def _hp_text(t) -> str:
        s = f"{t['hp']} of {t['max_hp']} hit points"
        if t["nonlethal"]:
            s += f", {t['nonlethal']} nonlethal"
        if t["conditions"]:
            s += ", " + ", ".join(c["name"] for c in t["conditions"])
        return s

    # ---- views -------------------------------------------------------------------------------------------------
    def view(self) -> str:
        """What a seat sees: the board, the order and everyone's state (hit points are visible in this test)."""
        out = [self.board.draw(self.tokens.values()),
               "Tokens: " + "; ".join(f"{t['mark']} {t['name']} ({t['side']}) {self._where(t)}, {self._hp_text(t)}"
                                      for t in self.tokens.values())]
        if self.order:
            out.append(f"Round {self.round}. Order: " + ", ".join(self.order) + f". Now: {self.current()}.")
        return "\n".join(out)


    def export(self) -> dict:
        """Everything the watch page (packs/fantasy/watch.html) needs: the map, the record and a frame per entry."""
        return {"board": self.inputs[0]["board"], "record": self.record, "frames": self.frames, "head": self.head}


def replay(inputs: list) -> Table:
    """Rebuild a table from its inputs. Refused calls are kept in the inputs and refused again the same way."""
    setup = inputs[0]
    t = Table(setup["seed"], setup["board"], setup["tokens"])
    for call in inputs[1:]:
        try:
            if call["call"] == "start":
                t.start(call["initiative"], call["cite"], call["why"])
            elif call["call"] == "rule":
                t.rule(call["ruling"])
            elif call["call"] == "end_turn":
                t.end_turn()
            elif call["call"] == "delay":
                t.delay(call["after"], call["cite"], call["why"])
        except RulingError:
            pass
    return t
