import math, os
HERE = os.path.dirname(os.path.abspath(__file__))
S, W = 16, 400
CX, CY = 200, 92
RED, BLUE, INK, STEEL = "#d6453d", "#2f6fd0", "#1b1b1b", "#7d8590"

def disc(angle, r=6.5):
    l = r * S
    return (f'<g transform="translate({CX},{CY}) rotate({angle})">'
            f'<rect x="{-l}" y="-8" width="{2*l}" height="8" fill="#f2d33c" stroke="#8a8a8a"/>'
            f'<rect x="{-l}" y="0" width="{2*l}" height="8" fill="#2b2b2b" stroke="#8a8a8a"/>'
            f'<rect x="-48" y="-4" width="48" height="8" fill="{BLUE}"/><rect x="0" y="-4" width="48" height="8" fill="{RED}"/>'
            f'<text x="-24" y="3.5" class="pole">S</text><text x="24" y="3.5" class="pole">N</text>'
            f'<circle r="5" fill="#c87533" stroke="#7a4a20"/></g>')

def ucore(poles):
    px, top, bot = 3.6 * S, CY + 14, CY + 150
    s = []
    for sx, p in zip((-1, 1), poles):
        x = CX + sx * px
        s.append(f'<rect x="{x-7}" y="{top}" width="14" height="{bot-top}" fill="{STEEL}" stroke="#555"/>')
        if p:
            col = RED if p == "N" else BLUE
            s.append(f'<rect x="{x-7}" y="{top}" width="14" height="14" fill="{col}"/><text x="{x}" y="{top+11}" class="pole">{p}</text>')
    s.append(f'<rect x="{CX-px-7}" y="{bot}" width="{2*px+14}" height="16" fill="{STEEL}" stroke="#555"/>')
    for k in range(13):
        s.append(f'<rect x="{CX-34+k*5.2}" y="{bot-5}" width="4.4" height="26" rx="2" fill="#c87533" stroke="#8a4e1f" stroke-width="0.6"/>')
    s.append(f'<text x="{CX+px+16}" y="{bot+12}" class="note" text-anchor="start">wound coil</text>')
    s.append(f'<text x="{CX+px+16}" y="{top+40}" class="note" text-anchor="start">U-shaped core</text>')
    s.append(f'<text x="{CX+px+16}" y="{top+56}" class="note" text-anchor="start">(special steel that</text>')
    s.append(f'<text x="{CX+px+16}" y="{top+72}" class="note" text-anchor="start">stays magnetised)</text>')
    return "".join(s)

def arc():
    r = 6.5 * S + 10
    a0, a1 = 12, -32
    p0 = (CX + r * math.cos(math.radians(a0)), CY + r * math.sin(math.radians(a0)))
    p1 = (CX + r * math.cos(math.radians(a1)), CY + r * math.sin(math.radians(a1)))
    return (f'<path d="M{p0[0]:.1f},{p0[1]:.1f} A{r},{r} 0 0 0 {p1[0]:.1f},{p1[1]:.1f}" '
            f'stroke="{INK}" stroke-width="2.2" fill="none" marker-end="url(#ah)"/>')

def drum_panel():
    r = 6.5 * S
    s = [f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="none" stroke="#999" stroke-dasharray="5 4"/>',
         f'<text x="{CX-r-6}" y="{CY-r+30}" class="note" text-anchor="end">swing</text>',
         f'<text x="{CX-r-6}" y="{CY-r+46}" class="note" text-anchor="end">circle</text>',
         disc(0)]
    top, fw = CY + r + 6, 5 * S
    s += [f'<rect x="{CX-12}" y="{top}" width="24" height="56" fill="#9aa0a8" stroke="#6b7078"/>',
          f'<rect x="{CX-fw/2}" y="{top}" width="{fw}" height="8" fill="#9aa0a8" stroke="#6b7078"/>']
    for k in range(9):
        s.append(f'<rect x="{CX-fw/2+4}" y="{top+9+k*4.5}" width="{fw-8}" height="4" rx="2" fill="#c87533" stroke="#8a4e1f" stroke-width="0.6"/>')
    s.append(f'<path d="M{CX+fw/2+14},{CY+6} L{CX+fw/2+14},{top}" stroke="{RED}" stroke-width="1.6" marker-start="url(#ahr)" marker-end="url(#ahr)"/>')
    s.append(f'<text x="{CX+fw/2+22}" y="{(CY+top)/2+5}" class="push" text-anchor="start">~7 mm</text>')
    s.append(f'<text x="{CX+fw/2+8}" y="{top+40}" class="note" text-anchor="start">our drum coil</text>')
    return "".join(s)

defs = ('<defs><marker id="ah" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>'
        '<marker id="ahr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{RED}"/></marker></defs>')

def svg(body, h, y0=0):
    return f'<svg width="{W}" height="{h}" viewBox="0 {y0} {W} {h}">{defs}{body}</svg>'

html = ['<!doctype html><html><head><meta charset="utf-8"><title>Commercial flip discs</title><style>',
        'body{margin:0;background:#fff;color:#1b1b1b;font:15px/1.4 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;width:420px}',
        'h1{font-size:20px;margin:16px 16px 2px}.sub{margin:0 16px 6px;color:#555;font-size:14px}',
        '.p{margin:10px 10px 0;padding:6px 6px 10px;border-top:1px solid #e3e3e3}.p h2{font-size:16px;margin:4px 6px 0}',
        '.p p{margin:4px 6px 0}svg{display:block}',
        'table{border-collapse:collapse;margin:6px;font-size:14px;width:calc(100% - 12px)}td,th{border-top:1px solid #e3e3e3;padding:5px 4px;vertical-align:top;text-align:left}th{font-size:13px;color:#555}',
        '.pole{font:bold 10px sans-serif;fill:#fff;text-anchor:middle}.push{font:bold 12px sans-serif;fill:#d6453d}',
        '.note{font:12px sans-serif;fill:#666}',
        '</style></head><body><h1>How commercial flip discs do it</h1>',
        '<p class="sub">Side view along the axle; you look from the top. The disc is yellow on the front and black on the back.</p>']
html.append('<div class="p"><h2>1. A thin disc and a U-shaped electromagnet</h2>'
            + svg(disc(8) + ucore(("N", "S")) + arc(), 262, 8) +
            '<p>The magnet lies flat inside the disc, one pole each side of the axle. Behind it, a coil is wound on a '
            'U-shaped core whose two prongs reach right up to the disc, one under each end of the magnet. A pulse turns '
            'the prongs into N and S and the disc flips. The disc leans on a prong in each state, and the core stays '
            'magnetised after the pulse, so it holds the disc with the power off.</p></div>')
html.append('<div class="p"><h2>2. Why our coil can\'t copy it</h2>'
            + svg(drum_panel(), 290, -14) +
            '<p>The prongs are the trick: they are iron, so they carry the coil\'s pull forward to the disc. A disc '
            'swings through a circle as wide as itself, so a coil without prongs has to sit outside that circle, about '
            '7 mm away, where it is roughly 5-10 times weaker. Our drum coil has one pole facing out and no prongs. '
            'The deep rotor works because the rotor carries the magnet out to the coil instead.</p></div>')
html.append('<div class="p"><h2>3. What each dot would need</h2><table>'
            '<tr><th></th><th>Commercial disc</th><th>Our dots</th></tr>'
            '<tr><td>Coil</td><td>Wound onto a U-shaped core. Not an off-the-shelf part, so wound by hand or custom-made</td>'
            '<td>Off-the-shelf drum coil, soldered on by the board factory</td></tr>'
            '<tr><td>Core</td><td>Special steel that stays magnetised, bent into a U. The costly, fiddly part: even the '
            'makers\' own patents say so</td><td>The drum coil\'s own ferrite; the magnet clings to it</td></tr>'
            '<tr><td>Per wall</td><td>3,840 cores to bend, wind, fit and wire</td><td>3,840 coils placed by machine</td></tr>'
            '</table></div></body></html>')
open(os.path.join(HERE, "commercial-flip-discs.html"), "w").write("\n".join(html))
