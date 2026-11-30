import math, os
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 400, 240
CX, CY, R = 200, 92, 56
RED, BLUE = "#d6453d", "#2f6fd0"

def octagon(r, half):
    # flats top/bottom; half = 'top' or 'bottom' polygon (split on the horizontal line)
    pts = [(r * math.cos(math.radians(22.5 + 45 * k)), r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    f = r * math.cos(math.radians(22.5))
    if half == "bottom":   # y > 0 in svg = down
        poly = [(f, 0)] + [p for p in pts if p[1] > 0] + [(-f, 0)]
        poly = [(f, 0), pts[0], pts[1], pts[2], pts[3], (-f, 0)]
    else:
        poly = [(-f, 0), pts[4], pts[5], pts[6], pts[7], (f, 0)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in poly)

def magnet(y, ):
    # rotor frame: N on the lower side for both magnets (one dipole through the rotor)
    w, h = 30, 18
    return (f'<rect x="{-w/2}" y="{y-h/2}" width="{w}" height="{h/2}" fill="{BLUE}"/>'
            f'<rect x="{-w/2}" y="{y}" width="{w}" height="{h/2}" fill="{RED}"/>'
            f'<text x="0" y="{y-1.5}" class="pole">S</text>'
            f'<text x="0" y="{y+8}" class="pole">N</text>')

def rotor(angle):
    f = R * math.cos(math.radians(22.5))
    ym = f - 4 - 9
    return (f'<g transform="translate({CX},{CY}) rotate({angle})">'
            f'<polygon points="{octagon(R, "top")}" fill="#ffffff" stroke="#8a8a8a" stroke-width="1.5"/>'
            f'<polygon points="{octagon(R, "bottom")}" fill="#2b2b2b" stroke="#8a8a8a" stroke-width="1.5"/>'
            f'<circle r="3.5" fill="#c87533" stroke="#7a4a20"/>'
            + magnet(-ym) + magnet(ym) + '</g>')

def coil(pole, wires):
    top = CY + R + 12
    s = []
    s.append(f'<rect x="{CX-11}" y="{top}" width="22" height="60" fill="#9aa0a8" stroke="#6b7078"/>')
    for k in range(9):
        y = top + 16 + k * 4.4
        s.append(f'<rect x="{CX-26}" y="{y}" width="52" height="4" rx="2" fill="#c87533" stroke="#8a4e1f" stroke-width="0.6"/>')
    if pole:
        col = RED if pole == "N" else BLUE
        s.append(f'<rect x="{CX-11}" y="{top}" width="22" height="13" fill="{col}"/>')
        s.append(f'<text x="{CX}" y="{top+10.5}" class="pole">{pole}</text>')
        s.append(f'<text x="{CX+34}" y="{top-1}" class="push">push</text>')
        s.append(f'<path d="M{CX+22},{top-12} l0,9 M{CX+19},{top-9} l3,-3 l3,3 M{CX+19},{top-6} l3,3 l3,-3" stroke="{RED}" stroke-width="1.6" fill="none"/>')
    else:
        s.append(f'<text x="{CX+36}" y="{top+10}" class="note" text-anchor="start">plain iron</text>')
    yb = top + 56
    for sx, lab in zip((-1, 1), wires):
        x = CX + sx * 26
        s.append(f'<path d="M{x},{yb-4} L{x + sx*14},{yb-4} L{x + sx*14},{yb+10}" stroke="#555" stroke-width="1.5" fill="none"/>')
        s.append(f'<text x="{x + sx*27}" y="{yb+14}" class="wire">{lab}</text>')
    return "".join(s)

def arc(cw):
    r = 74
    a0, a1 = (-75, 15) if cw else (15, -75)
    p0 = (CX + r * math.cos(math.radians(a0)), CY + r * math.sin(math.radians(a0)))
    p1 = (CX + r * math.cos(math.radians(a1)), CY + r * math.sin(math.radians(a1)))
    return (f'<path d="M{p0[0]:.1f},{p0[1]:.1f} A{r},{r} 0 0 {1 if cw else 0} {p1[0]:.1f},{p1[1]:.1f}" '
            f'stroke="#222" stroke-width="2.2" fill="none" marker-end="url(#ah)"/>')

def tilt_mark():
    # dashed level line + "10°"
    return (f'<line x1="{CX-R-16}" y1="{CY}" x2="{CX-R+4}" y2="{CY}" stroke="#999" stroke-dasharray="3 3"/>')

panels = [
    ("1. At rest, no power", 10, None, ("", ""), None,
     "You see the <b>white</b> face. The coil is off, so its core is plain iron, and it holds the "
     "nearest magnet the way your steel screw did. The stop holds the rotor 10&deg; off level."),
    ("2. Pulse one way (about 20 ms)", 10, "N", ("+", "&minus;"), True,
     "Current through the coil makes the top of the core a <b>N</b> pole. N pushes the magnet's N "
     "face away, and because the rotor sits tilted, the push turns it."),
    ("3. Pulse over, still no power", 170, None, ("", ""), None,
     "The rotor swung over. The other magnet is now nearest the core, and the iron holds it: "
     "the dot stays <b>black</b> with the power off."),
    ("4. Pulse the other way", 170, "S", ("&minus;", "+"), False,
     "Reverse the current (swap the wires) and the top of the core becomes <b>S</b>. S pushes "
     "this magnet's S face away, and the dot flips back to white."),
]

defs = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#222"/></marker></defs>')
html = ['<!doctype html><html><head><meta charset="utf-8"><title>How the coil flips a dot</title><style>',
        'body{margin:0;background:#fff;color:#1b1b1b;font:15px/1.4 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;width:420px}',
        'h1{font-size:20px;margin:16px 16px 2px}.sub{margin:0 16px 6px;color:#555;font-size:14px}',
        '.p{margin:10px 10px 0;padding:6px 6px 10px;border-top:1px solid #e3e3e3}.p h2{font-size:16px;margin:4px 6px 0}',
        '.p p{margin:2px 6px 0}svg{display:block}',
        '.pole{font:bold 10px sans-serif;fill:#fff;text-anchor:middle}.push{font:bold 12px sans-serif;fill:#d6453d}',
        '.note{font:12px sans-serif;fill:#666}.wire{font:bold 17px sans-serif;fill:#333;text-anchor:middle}',
        '.key{margin:12px 16px 16px;color:#444;font-size:13px}',
        '</style></head><body>',
        '<h1>How the coil flips a dot</h1>',
        '<p class="sub">Side view, looking along the axle. You see the top face; the coil sits under the rotor.</p>']
for title, ang, pole, wires, cw, text in panels:
    svg = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}">', defs, tilt_mark(), rotor(ang), coil(pole, wires)]
    if cw is not None:
        svg.append(arc(cw))
    svg.append('</svg>')
    html.append(f'<div class="p"><h2>{title}</h2>{"".join(svg)}<p>{text}</p></div>')
html.append('<p class="key">Magnets: <b style="color:#d6453d">red = N</b>, <b style="color:#2f6fd0">blue = S</b>. '
            'Both point the same way through the rotor, so it acts like one compass needle. '
            'Copper dot = the axle; dashed line = level.</p></body></html>')
open(os.path.join(HERE, "how-the-coil-flips.html"), "w").write("\n".join(html))
