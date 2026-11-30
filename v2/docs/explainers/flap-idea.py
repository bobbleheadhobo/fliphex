import math, os
HERE = os.path.dirname(os.path.abspath(__file__))
S = 16                      # px per mm
W, H = 400, 262
HX, BASE = 200, 172         # hinge x, base top (svg y)
T, L, DELTA = 2.0, 7.0, 2.8 # flap thickness, length, magnet distance from hinge (mm)
HY = BASE - T / 2 * S - 1   # hinge axle height
RED, BLUE, INK = "#d6453d", "#2f6fd0", "#1b1b1b"

def base():
    s = [f'<rect x="{HX-7.5*S}" y="{BASE}" width="{7.5*S}" height="{0.9*S}" fill="#2b2b2b"/>',
         f'<rect x="{HX}" y="{BASE}" width="{7.5*S}" height="{0.9*S}" fill="#ffffff" stroke="#8a8a8a"/>',
         f'<rect x="{HX-7.5*S}" y="{BASE}" width="{15*S}" height="{0.9*S}" fill="none" stroke="#8a8a8a"/>',
         f'<text x="{HX-7.5*S}" y="{BASE+0.9*S+15}" class="note" text-anchor="start">black half</text>',
         f'<text x="{HX+7.5*S}" y="{BASE+0.9*S+15}" class="note" text-anchor="end">white half</text>']
    return "".join(s)

def flap(angle):
    # drawn lying to the LEFT of the hinge at angle 0; white face up, black face down
    t, l = T * S, L * S
    m = (f'<rect x="{-DELTA*S-24}" y="{-9}" width="48" height="9" fill="{BLUE}"/>'
         f'<rect x="{-DELTA*S-24}" y="0" width="48" height="9" fill="{RED}"/>'
         f'<text x="{-DELTA*S}" y="-1.5" class="pole">S</text><text x="{-DELTA*S}" y="8" class="pole">N</text>')
    return (f'<g transform="translate({HX},{HY}) rotate({angle})">'
            f'<rect x="{-l}" y="{-t/2}" width="{l}" height="{t/2}" fill="#ffffff" stroke="#8a8a8a"/>'
            f'<rect x="{-l}" y="0" width="{l}" height="{t/2}" fill="#2b2b2b" stroke="#8a8a8a"/>'
            f'<circle r="{t/2+2}" fill="#d9d9d9" stroke="#8a8a8a"/>'
            + m +
            f'<circle r="5" fill="#c87533" stroke="#7a4a20"/></g>')

def coil(pole):
    top = BASE + 0.9 * S + 3
    fw = 5.0 * S
    s = [f'<rect x="{HX-12}" y="{top}" width="24" height="56" fill="#9aa0a8" stroke="#6b7078"/>',
         f'<rect x="{HX-fw/2}" y="{top}" width="{fw}" height="8" fill="#9aa0a8" stroke="#6b7078"/>',
         f'<rect x="{HX-fw/2}" y="{top+50}" width="{fw}" height="8" fill="#9aa0a8" stroke="#6b7078"/>']
    for k in range(9):
        s.append(f'<rect x="{HX-fw/2+4}" y="{top+9+k*4.5}" width="{fw-8}" height="4" rx="2" fill="#c87533" stroke="#8a4e1f" stroke-width="0.6"/>')
    if pole:
        col = RED if pole == "N" else BLUE
        s.append(f'<rect x="{HX-fw/2}" y="{top}" width="{fw}" height="8" fill="{col}"/><text x="{HX}" y="{top+7.5}" class="pole">{pole}</text>')
        s.append(f'<text x="{HX+fw/2+8}" y="{top+32}" class="push" text-anchor="start">coil on</text>')
    else:
        s.append(f'<text x="{HX+fw/2+8}" y="{top+32}" class="note" text-anchor="start">coil off: plain iron</text>')
    return "".join(s)

def arc(cw):
    r = 70
    a0, a1 = (200, 300) if cw else (-20, -120)
    p0 = (HX + r * math.cos(math.radians(a0)), HY + r * math.sin(math.radians(a0)))
    p1 = (HX + r * math.cos(math.radians(a1)), HY + r * math.sin(math.radians(a1)))
    return (f'<path d="M{p0[0]:.1f},{p0[1]:.1f} A{r},{r} 0 0 {1 if cw else 0} {p1[0]:.1f},{p1[1]:.1f}" '
            f'stroke="{INK}" stroke-width="2.2" fill="none" marker-end="url(#ah)"/>')

def eye(y0):
    return (f'<text x="{W-12}" y="{y0+16}" class="note" text-anchor="end">you look from here</text>'
            f'<path d="M{W-60},{y0+22} l0,16" stroke="#666" stroke-width="1.5" marker-end="url(#ah2)"/>')

defs = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>'
        '<marker id="ah2" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M0,0 L10,5 L0,10 z" fill="#666"/></marker></defs>')

def front(state):
    s, x0, y0 = 7, 0, 0
    if state == "white":
        left = '<rect x="2" y="2" width="56" height="116" fill="#fff" stroke="#8a8a8a"/>'
        right = '<rect x="60" y="2" width="58" height="116" fill="#fff" stroke="#ccc"/>'
    else:
        left = '<rect x="2" y="2" width="58" height="116" fill="#2b2b2b" stroke="#ccc"/>'
        right = '<rect x="62" y="2" width="56" height="116" fill="#2b2b2b" stroke="#8a8a8a"/>'
    return (f'<svg width="120" height="120" viewBox="0 0 120 120"><rect width="120" height="120" fill="#eee"/>{left}{right}'
            '<line x1="60" y1="0" x2="60" y2="120" stroke="#c87533" stroke-width="2"/></svg>')

panels = [
    ("A. White", 0, None, None,
     "The flap lies flat on the left half, white side up, and the right half of the base is white. "
     "The magnet sits next to the hinge, over the edge of the coil's iron core, and its pull on the iron holds the flap flat. The base itself is the stop: no track, no pin."),
    ("B. Pulse", 60, "N", True,
     "The coil turns the top of its core into N. That pushes the magnet's N face, and the flap swings up and over like a page."),
    ("C. Black", 180, None, None,
     "The flap lies flat on the right half, black side up, and the left half of the base is black. "
     "The magnet is over the iron again, so it is held flat with no power. Reverse the current to turn it back."),
]
html = ['<!doctype html><html><head><meta charset="utf-8"><title>Hinged flap idea</title><style>',
        'body{margin:0;background:#fff;color:#1b1b1b;font:15px/1.4 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;width:420px}',
        'h1{font-size:20px;margin:16px 16px 2px}.sub{margin:0 16px 6px;color:#555;font-size:14px}',
        '.p{margin:10px 10px 0;padding:6px 6px 10px;border-top:1px solid #e3e3e3}.p h2{font-size:16px;margin:4px 6px 0}',
        '.p p{margin:2px 6px 0}svg{display:block}.row{display:flex;gap:28px;margin:8px 6px;align-items:flex-end}.row div{text-align:center;font-size:13px;color:#444}',
        '.pole{font:bold 10px sans-serif;fill:#fff;text-anchor:middle}.push{font:bold 12px sans-serif;fill:#d6453d}',
        '.note{font:12px sans-serif;fill:#666}',
        '</style></head><body><h1>Idea: a hinged flap</h1>',
        '<p class="sub">Top view, looking down the hinge (the copper dot is the axle). The flap is half the square and turns over like a page.</p>']
for title, ang, pole, cw, text in panels:
    y0 = 0 if cw else 112
    svg = [f'<svg width="{W}" height="{H-y0}" viewBox="0 {y0} {W} {H-y0}">', defs, eye(y0) if title.startswith("A") else "",
           base(), coil(pole), flap(ang)]
    if cw is not None:
        svg.append(arc(cw))
    svg.append('</svg>')
    html.append(f'<div class="p"><h2>{title}</h2>{"".join(svg)}<p>{text}</p></div>')
html.append('<div class="p"><h2>What you see (front)</h2><div class="row">'
            f'<div>{front("white")}white</div><div>{front("black")}black</div></div>'
            '<p>Flap plus the uncovered half: the whole square changes colour. The copper line is the hinge.</p></div></body></html>')
open(os.path.join(HERE, "flap-idea.html"), "w").write("\n".join(html))
