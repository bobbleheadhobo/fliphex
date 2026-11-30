import math, os
HERE = os.path.dirname(os.path.abspath(__file__))
S = 13.0
W = 400
R, F, E, DROP = 7.25, 6.4, 1.8, None
DROP = R - F                              # how far the axle drops when a flat sits on the base
CX, BASE = 200, 196                       # rotor x, base top (svg y)
RED, BLUE, INK = "#d6453d", "#2f6fd0", "#1b1b1b"

def half(front):
    pts, n = [], 60
    a0 = math.asin(F / R)                 # where the flat meets the arc (angle from the x axis)
    sgn = -1 if front else 1
    for k in range(n + 1):                # arc from the right end of the split line, round to the flat
        a = a0 * k / n
        pts.append((R * math.cos(a), sgn * R * math.sin(a)))
    pts += [(-R * math.cos(a0 * k / n), sgn * R * math.sin(a0 * k / n)) for k in range(n, -1, -1)]
    return " ".join(f"{x*S:.1f},{y*S:.1f}" for x, y in pts)

def magnet(x, y):
    w, h = 32, 16
    x, y = x * S, y * S
    return (f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h/2}" fill="{BLUE}"/>'
            f'<rect x="{x-w/2}" y="{y}" width="{w}" height="{h/2}" fill="{RED}"/>'
            f'<text x="{x}" y="{y-1.5}" class="pole">S</text><text x="{x}" y="{y+7.5}" class="pole">N</text>')

def rotor(angle, lift):
    cy = BASE - F * S - lift * S
    ym = F - 0.4 - 0.6
    return (f'<g transform="translate({CX},{cy:.1f}) rotate({angle})">'
            f'<polygon points="{half(True)}" fill="#fff" stroke="#8a8a8a" stroke-width="1.5"/>'
            f'<polygon points="{half(False)}" fill="#2b2b2b" stroke="#8a8a8a" stroke-width="1.5"/>'
            + magnet(E, ym) + magnet(-E, -ym) +
            '<circle r="4" fill="#c87533" stroke="#7a4a20"/></g>'), cy

def slot(cy_seated):
    top = cy_seated - DROP * S - 6
    return (f'<rect x="{CX-6}" y="{top:.1f}" width="12" height="{DROP*S+12:.1f}" rx="6" fill="none" '
            f'stroke="#666" stroke-width="1.3" stroke-dasharray="3 2"/>')

def base_and_coil(pole):
    s = [f'<rect x="{CX-7.5*S}" y="{BASE}" width="{15*S}" height="{0.8*S}" fill="#d9d9d9" stroke="#8a8a8a"/>']
    top, cx, fw = BASE + 0.8 * S + 3, CX + E * S, 5.0 * S
    s += [f'<rect x="{cx-11}" y="{top}" width="22" height="46" fill="#9aa0a8" stroke="#6b7078"/>',
          f'<rect x="{cx-fw/2}" y="{top}" width="{fw}" height="7" fill="#9aa0a8" stroke="#6b7078"/>',
          f'<rect x="{cx-fw/2}" y="{top+40}" width="{fw}" height="7" fill="#9aa0a8" stroke="#6b7078"/>']
    for k in range(7):
        s.append(f'<rect x="{cx-fw/2+4}" y="{top+8+k*4.5}" width="{fw-8}" height="4" rx="2" fill="#c87533" stroke="#8a4e1f" stroke-width="0.6"/>')
    if pole:
        col = RED if pole == "N" else BLUE
        s.append(f'<rect x="{cx-fw/2}" y="{top}" width="{fw}" height="7" fill="{col}"/><text x="{cx}" y="{top+6.5}" class="pole">{pole}</text>')
        s.append(f'<text x="{cx+fw/2+8}" y="{top+28}" class="push" text-anchor="start">coil on</text>')
    else:
        s.append(f'<text x="{cx+fw/2+8}" y="{top+28}" class="note" text-anchor="start">coil off</text>')
    s.append(f'<text x="{CX-7.5*S}" y="{BASE+0.8*S+15}" class="note" text-anchor="start">base</text>')
    return "".join(s)

def arc(cy):
    r = R * S + 16
    a0, a1 = 40, -40
    p0 = (CX + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
    p1 = (CX + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1)))
    return (f'<path d="M{p0[0]:.1f},{p0[1]:.1f} A{r},{r} 0 0 0 {p1[0]:.1f},{p1[1]:.1f}" '
            f'stroke="{INK}" stroke-width="2.2" fill="none" marker-end="url(#ah)"/>')

defs = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>'
        '<marker id="ah2" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M0,0 L10,5 L0,10 z" fill="#666"/></marker></defs>')

panels = [
    ("A. White", 0, 0.0, None, False,
     "The rotor sits on its flat black face, like a pencil lying on a table. The magnet over the coil pulls it "
     "down onto that flat, so it can't rock. The axle sits in a short slot (dashed) instead of a round hole, so the "
     "rotor can settle the last millimetre onto the base."),
    ("B. Pulse", -70, DROP, "N", True,
     "The coil pushes the magnet. The magnet sits off-centre, so the push lifts the rotor up the slot and turns it."),
    ("C. Black", -180, 0.0, None, False,
     "It tips over onto its white face and settles again. The other magnet is now over the coil and holds it down. "
     "Reverse the current and it carries on round the same way."),
]
html = ['<!doctype html><html><head><meta charset="utf-8"><title>Seated rotor idea</title><style>',
        'body{margin:0;background:#fff;color:#1b1b1b;font:15px/1.4 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;width:420px}',
        'h1{font-size:20px;margin:16px 16px 2px}.sub{margin:0 16px 6px;color:#555;font-size:14px}',
        '.p{margin:10px 10px 0;padding:6px 6px 10px;border-top:1px solid #e3e3e3}.p h2{font-size:16px;margin:4px 6px 0}',
        '.p p{margin:2px 6px 0}svg{display:block}',
        '.pole{font:bold 9px sans-serif;fill:#fff;text-anchor:middle}.push{font:bold 12px sans-serif;fill:#d6453d}',
        '.note{font:12px sans-serif;fill:#666}',
        '</style></head><body><h1>Idea: a rotor that sits down</h1>',
        '<p class="sub">Side view along the axle, like the first diagram. Same deep rotor and two magnets, '
        'but with two flat faces and round sides, and no stop groove.</p>']
for title, ang, lift, pole, arrow, text in panels:
    y0 = 0 if arrow else 18
    g, cy = rotor(ang, lift)
    svg = [f'<svg width="{W}" height="{280-y0}" viewBox="0 {y0} {W} {280-y0}">', defs]
    if title.startswith("A"):
        svg.append(f'<text x="{W-12}" y="{y0+16}" class="note" text-anchor="end">you look from here</text>'
                   f'<path d="M{W-60},{y0+22} l0,16" stroke="#666" stroke-width="1.5" marker-end="url(#ah2)"/>')
    svg += [base_and_coil(pole), g, slot(BASE - F * S)]
    if arrow:
        svg.append(arc(cy))
    svg.append('</svg>')
    html.append(f'<div class="p"><h2>{title}</h2>{"".join(svg)}<p>{text}</p></div>')
html.append('</body></html>')
open(os.path.join(HERE, "seated-rotor-idea.html"), "w").write("\n".join(html))
