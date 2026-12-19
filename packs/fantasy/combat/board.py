"""The board: a grid of 5-foot squares, read from a small map file and drawn as text.

Squares are named like a chess board turned on its side: a column letter (A, B, C ...) and a row number
(1 at the top). The board knows walls, doors, furniture and rough ground. It does not know any rules beyond
"can a token stand here" and "what does this path cost in squares"; the referee rules the rest.

Map file (JSON):
  {"name": "...", "scene": "...", "background": "file.svg",
   "rows": ["#####", "#..T#", ...],                 # one string per row, one character per square
   "legend": {"#": {"name": "wall", "blocks": true},
              "T": {"name": "table", "difficult": true, "cover": true}, ...}}
"." is always plain floor. A character not in the legend is refused.
"""
import json

FLOOR = {"name": "floor"}
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class BoardError(ValueError):
    pass


def square_name(col: int, row: int) -> str:
    return f"{LETTERS[col]}{row + 1}"


def parse_square(name: str):
    """'D5' -> (3, 4). Refuses anything else."""
    name = name.strip().upper()
    if len(name) < 2 or name[0] not in LETTERS or not name[1:].isdigit():
        raise BoardError(f"not a square: {name!r} (use a letter and a number, like D5)")
    return LETTERS.index(name[0]), int(name[1:]) - 1


class Board:
    def __init__(self, spec: dict):
        rows = spec.get("rows")
        if not rows or not all(isinstance(r, str) for r in rows):
            raise BoardError("a map needs rows")
        width = len(rows[0])
        if width > len(LETTERS) or any(len(r) != width for r in rows):
            raise BoardError("every row must have the same length, at most 26 squares")
        legend = {".": FLOOR}
        for ch, info in (spec.get("legend") or {}).items():
            if len(ch) != 1 or not isinstance(info, dict) or "name" not in info:
                raise BoardError(f"bad legend entry {ch!r}")
            legend[ch] = info
        for r in rows:
            for ch in r:
                if ch not in legend:
                    raise BoardError(f"map character {ch!r} is not in the legend")
        self.name = spec.get("name", "")
        self.scene = spec.get("scene", "")
        self.background = spec.get("background", "")
        self.rows = rows
        self.legend = legend
        self.width, self.height = width, len(rows)

    @classmethod
    def load(cls, path: str) -> "Board":
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def feature(self, col: int, row: int) -> dict:
        if not (0 <= col < self.width and 0 <= row < self.height):
            raise BoardError(f"{square_name(col, row) if col < 26 else '?'} is off the board")
        return self.legend[self.rows[row][col]]

    def inside(self, col: int, row: int) -> bool:
        return 0 <= col < self.width and 0 <= row < self.height

    def blocks(self, col, row) -> bool:
        return bool(self.feature(col, row).get("blocks"))

    def difficult(self, col, row) -> bool:
        return bool(self.feature(col, row).get("difficult"))

    def path_cost(self, start, path, occupied=frozenset(), passable=frozenset(), five_foot=False):
        """Squares a path costs, counting diagonals 5-10-5 and rough ground double.

        start: (col, row); path: list of (col, row), each next to the one before.
        occupied: squares with a token the mover may not pass (enemies); passable: squares it may pass but not
        end in (allies). Raises BoardError with a plain-words reason if the path is not allowed.
        """
        cost, diagonals, here = 0, 0, start
        for i, sq in enumerate(path):
            col, row = sq
            dc, dr = col - here[0], row - here[1]
            if max(abs(dc), abs(dr)) != 1:
                raise BoardError(f"{square_name(*sq)} is not next to {square_name(*here)}")
            if not self.inside(col, row) or self.blocks(col, row):
                raise BoardError(f"{square_name(*sq)} is blocked ({self.feature(col, row)['name']})")
            if sq in occupied:
                raise BoardError(f"{square_name(*sq)} is held by an opponent")
            diag = dc != 0 and dr != 0
            if diag and (self.blocks(here[0] + dc, here[1]) or self.blocks(here[0], here[1] + dr)):
                raise BoardError(f"cannot cut the corner from {square_name(*here)} to {square_name(*sq)}")
            if diag:
                diagonals += 1
                step = 2 if diagonals % 2 == 0 else 1
            else:
                step = 1
            if self.difficult(col, row):
                if five_foot:
                    raise BoardError(f"no 5-foot step into rough ground ({square_name(*sq)})")
                step = 3 if diag else 2
            cost += step
            here = sq
        if path and path[-1] in passable:
            raise BoardError(f"cannot end the move in an occupied square ({square_name(*path[-1])})")
        return cost

    def draw(self, tokens) -> str:
        """The board as text: column letters on top, row numbers on the left, tokens by their mark."""
        at = {}
        for t in tokens:
            if t.get("pos") is not None:
                at[tuple(t["pos"])] = t["mark"]
        head = "    " + " ".join(LETTERS[c] for c in range(self.width))
        lines = [head]
        for r in range(self.height):
            cells = [at.get((c, r), self.rows[r][c]) for c in range(self.width)]
            lines.append(f"{r + 1:>3} " + " ".join(cells))
        keys = sorted((ch, info["name"]) for ch, info in self.legend.items() if ch != ".")
        lines.append("Key: . floor, " + ", ".join(f"{ch} {name}" for ch, name in keys))
        return "\n".join(lines)
