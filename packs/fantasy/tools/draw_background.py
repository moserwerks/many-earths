"""Draw a scene's background picture (SVG) from its map.json, so the picture always matches the grid.

    python3 -m packs.fantasy.tools.draw_background packs/fantasy/scenes/drowned-bell

Squares are 48 pixels. The picture is only a backdrop: the map's legend is what the table rules by.
"""
import json
import os
import sys

S = 48
FILL = {  # mark -> drawing; anything not listed is plain floor
    "#": '<rect x="{x}" y="{y}" width="48" height="48" fill="#3b3430"/><path d="M{x} {y2}h48M{x} {y3}h48" stroke="#2a2522" stroke-width="2"/>',
    "+": '<rect x="{x}" y="{y}" width="48" height="48" fill="#6b4a2b"/><circle cx="{cx2}" cy="{cy}" r="3" fill="#c9a24a"/>',
    "B": '<rect x="{x}" y="{y4}" width="48" height="40" fill="#5a3a22" stroke="#2e1e12" stroke-width="2"/><rect x="{x}" y="{y4}" width="48" height="8" fill="#7a5233"/>',
    "F": '<rect x="{x2}" y="{y2}" width="40" height="40" fill="#555" stroke="#333" stroke-width="3"/><rect x="{x8}" y="{y8}" width="32" height="28" fill="#1d1d1d"/>',
    "T": '<circle cx="{cx}" cy="{cy}" r="19" fill="#7a5233" stroke="#3e2914" stroke-width="3"/><circle cx="{cx3}" cy="{cy3}" r="5" fill="#b08a4a"/>',
    "h": '<circle cx="{cx}" cy="{cy}" r="10" fill="#6b4a2b" stroke="#3e2914" stroke-width="2"/>',
    "~": '<ellipse cx="{cx}" cy="{cy}" rx="22" ry="14" fill="#a8822e" opacity="0.55"/>',
    "O": '<circle cx="{cx}" cy="{cy}" r="20" fill="#6b4a2b" stroke="#222" stroke-width="4"/><circle cx="{cx}" cy="{cy}" r="12" fill="none" stroke="#222" stroke-width="2"/>',
    "S": '<g stroke="#2e1e12" stroke-width="2"><rect x="{x}" y="{y}" width="48" height="48" fill="#5a3a22"/><path d="M{x} {y2}h48M{x} {y3}h48M{x} {y5}h48"/></g>',
    "x": '<rect x="{x8}" y="{y8}" width="32" height="24" fill="#4a3a1a" stroke="#c9a24a" stroke-width="2"/><rect x="{cx_2}" y="{cy_2}" width="6" height="8" fill="#c9a24a"/>',
    "r": '<circle cx="{cx}" cy="{cy}" r="6" fill="#999"/><path d="M{cx} {cy}L{x} {y}" stroke="#c2a878" stroke-width="3"/>',
}


def draw(spec: dict) -> str:
    rows = spec["rows"]
    w, h = len(rows[0]) * S, len(rows) * S
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
           f'<rect width="{w}" height="{h}" fill="#8a6a46"/>']
    for r in range(len(rows)):  # floor planks
        out.append(f'<path d="M0 {r * S + 16}h{w}M0 {r * S + 32}h{w}" stroke="#7a5c3c" stroke-width="1"/>')
    for r, row in enumerate(rows):
        for c, mark in enumerate(row):
            x, y = c * S, r * S
            if mark in FILL:
                out.append(FILL[mark].format(x=x, y=y, x2=x + 4, y2=y + 16, y3=y + 32, y4=y + 4, y5=y + 44,
                                             x8=x + 8, y8=y + 12, cx=x + 24, cy=y + 24, cx2=x + 38, cx3=x + 30,
                                             cy3=y + 18, cx_2=x + 21, cy_2=y + 20))
    cx, cy = w // 2, h // 2  # the iron chandelier hangs over the middle of the room
    out.append(f'<g opacity="0.6"><circle cx="{cx}" cy="{cy}" r="40" fill="none" stroke="#222" stroke-width="5"/>'
               f'<circle cx="{cx}" cy="{cy}" r="6" fill="#222"/></g>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    folder = sys.argv[1]
    with open(os.path.join(folder, "map.json"), encoding="utf-8") as f:
        spec = json.load(f)
    with open(os.path.join(folder, spec.get("background", "background.svg")), "w", encoding="utf-8") as f:
        f.write(draw(spec))
