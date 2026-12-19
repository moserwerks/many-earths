"""The game 9 map as a picture for the show (test branch; Todd, Dec 19: "a graphical one for the game show").
Seats get the text screen (mapping.screen); this draws the same facts: inland countries on the top row, coastal
ones along the sea, a line for every border, an oil mark, and who can ship by sea. Plain SVG, no scripts."""
from html import escape
from itertools import permutations

W, H = 960, 600


def _cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    if len({a, b, c, d}) < 4:
        return False
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def layout(m):
    """Fixed positions: inland on the top row, coastal on the bottom row, ordered to cross the fewest borders
    (ties broken by code order, so the same map always draws the same)."""
    cs = m["countries"]
    inland = sorted(c for c in cs if not cs[c]["coast"])
    coast = sorted(c for c in cs if cs[c]["coast"])
    edges = sorted({tuple(sorted((a, b))) for a in cs for b in cs[a]["borders"]})
    best = None                                     # (crossings, row length of same-row borders, positions)
    for top in permutations(inland):
        for bot in permutations(coast):
            pos = {c: (W * (i + 1) // (len(top) + 1), 190) for i, c in enumerate(top)}
            pos.update({c: (W * (i + 1) // (len(bot) + 1), 380) for i, c in enumerate(bot)})
            n = sum(_cross(pos[a], pos[b], pos[c], pos[d]) for i, (a, b) in enumerate(edges) for c, d in edges[i + 1:])
            span = sum(abs(pos[a][0] - pos[b][0]) for a, b in edges if pos[a][1] == pos[b][1])
            if best is None or (n, span) < best[:2]:
                best = (n, span, pos)
    return best[2], edges


def render(m, names=None, values=None, title="Many Earths"):
    """m: the manifest's map. names: {code: country name}. values: a turn's values (for sea access), or None."""
    names = names or {}
    pos, edges = layout(m)
    cs = m["countries"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Georgia, serif">',
           f'<rect width="{W}" height="{H}" fill="#e9dfc7"/>',
           f'<path d="M0 {H - 140} Q {W // 4} {H - 175} {W // 2} {H - 145} T {W} {H - 150} V {H} H 0 Z" fill="#7fa7c4"/>',
           f'<text x="{W // 2}" y="{H - 45}" text-anchor="middle" font-size="26" fill="#eef4f8" letter-spacing="8">THE SEA</text>',
           f'<text x="24" y="40" font-size="26" fill="#3b2f22">{escape(title)}</text>']
    bowed = 0
    for a, b in edges:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        bow = 0
        between = [c for c, (x, y) in pos.items() if y == y1 and min(x1, x2) < x < max(x1, x2)]
        if y1 == y2 and between:                        # a border along one row that would hide behind a country
            bowed += 1                                  # arcs of different heights, so they can be told apart
            bow = (-1 if y1 > 250 else 1) * (60 + 30 * (bowed % 2))
        out.append(f'<path d="M{x1} {y1} Q {(x1 + x2) // 2} {(y1 + y2) // 2 + 2 * bow} {x2} {y2}" fill="none" '
                   f'stroke="#8a6d4b" stroke-width="4" stroke-dasharray="10 6"/>')
    for c in sorted(cs):
        x, y = pos[c]
        row = cs[c]
        sea = (values or {}).get(f"{c}.sea_access", 1_000_000 if row["coast"] else 0) > 0
        if row["coast"]:
            out.append(f'<line x1="{x}" y1="{y + 52}" x2="{x}" y2="{H - 150}" stroke="#5a86a6" stroke-width="5"/>')
        fill = "#d8c9a3" if row["coast"] else "#c4a77d"
        out.append(f'<circle cx="{x}" cy="{y}" r="58" fill="{fill}" stroke="{"#2f5f86" if sea else "#6b4f2e"}" stroke-width="6"/>')
        out.append(f'<text x="{x}" y="{y - 6}" text-anchor="middle" font-size="19" fill="#2b2118">{escape(names.get(c, c))}</text>')
        out.append(f'<text x="{x}" y="{y + 18}" text-anchor="middle" font-size="15" fill="#5a4a39">{c}</text>')
        tags = (["oil"] if row["oil"] else []) + (["ships by sea"] if sea else ["no sea access"])
        out.append(f'<text x="{x}" y="{y + 38}" text-anchor="middle" font-size="12" fill="#3b2f22">{escape(", ".join(tags))}</text>')
    out.append('<text x="24" y="66" font-size="14" fill="#3b2f22">Dashed lines are borders. A blue ring means the country can ship by sea.</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"
