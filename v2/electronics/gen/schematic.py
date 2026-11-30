"""Draw the FlipFlaps module schematic sheets (SVG + PNG) with schemdraw.
The PCB is generated from circuit.py; these drawings explain it."""
import os
import schemdraw
import schemdraw.elements as elm
import schemdraw.logic as logic

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "schematics")
os.makedirs(OUT, exist_ok=True)
schemdraw.config(fontsize=11, lw=1.2)


import circuit as _circuit  # noqa: E402

_REGS = _circuit.shift_bits(16, 16)["regs"]
_NAME = {"row_set": "ROW_SET", "row_rst": "ROW_RST", "col_h": "COL_H", "col_l": "COL_L"}
REG_ROLES = [f"U{k + 1} {_NAME[kind]}{first}-{first + 7}" for k, (kind, first) in enumerate(_REGS)]
SET_REGS = [f"U{k + 1}" for k, (kind, _) in enumerate(_REGS) if kind in ("row_set", "col_h")]
RST_REGS = [f"U{k + 1}" for k, (kind, _) in enumerate(_REGS) if kind in ("row_rst", "col_l")]


def save(d, name):
    d.save(os.path.join(OUT, name + ".svg"))
    d.save(os.path.join(OUT, name + ".png"), dpi=130)


# ---------------------------------------------------------------- sheet 1: matrix
def matrix():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.2)
        d += elm.Label().at((0, 9.6)).label("Sheet 1 - coil matrix (2 x 2 of R x C shown).  Every pixel: coil + 2 Schottky diodes", loc="right", fontsize=12)
        xs, ys = [3, 9], [7.5, 3.0]
        for r, y in enumerate(ys):
            d += elm.Line().at((0.6, y + 1.3)).to((12.5, y + 1.3)).color("#1f6b3a")
            d += elm.Label().at((0.5, y + 1.3)).label(f"SET{r}", loc="left", color="#1f6b3a")
            d += elm.Line().at((0.6, y - 1.3)).to((12.5, y - 1.3)).color("#c45c26")
            d += elm.Label().at((0.5, y - 1.3)).label(f"RST{r}", loc="left", color="#c45c26")
        for c, x in enumerate(xs):
            d += elm.Line().at((x, 9.2)).to((x, 0.6)).color("#257de0")
            d += elm.Label().at((x, 9.3)).label(f"COL{c}", loc="top", color="#257de0")
            for r, y in enumerate(ys):
                d += elm.Dot().at((x, y))
                L = d.add(elm.Inductor2(loops=3).right().at((x, y)).length(1.6).label(f"L{r}{c}\nCD54", loc="top", fontsize=9))
                n = L.end
                d += elm.Dot().at(n)
                d += elm.Line().at(n).right(0.6)
                p = (n[0] + 0.6, n[1])
                d += elm.Diode().at(p).up().to((p[0], y + 1.3)).label(f"DS{r}{c}", loc="right", fontsize=9)
                d += elm.Dot().at((p[0], y + 1.3))
                d += elm.Diode().at((p[0], y - 1.3)).up().to(p).label(f"DR{r}{c}", loc="right", fontsize=9)
                d += elm.Dot().at((p[0], y - 1.3))
        d += elm.Label().at((0.6, -0.2)).label(
            "Turn pixel ON (white): COLc -> +V (P-FET), SETr -> GND (N-FET): current COL -> coil -> DS -> SET.\n"
            "Turn pixel OFF (black): RSTr -> +V (P-FET), COLc -> GND (N-FET): current RST -> DR -> coil -> COL.\n"
            "Undriven lines float; the diodes block every path through more than one coil (checked in firmware ffl_electrical.cpp).",
            loc="right", fontsize=10)
    save(d, "1_matrix")


# ---------------------------------------------------------------- sheet 2: drivers
def drivers():
    # schemdraw FETs drawn "right": drain on top, source below, gate on the RIGHT
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=2.0)
        d += elm.Label().at((0, 12)).label("Sheet 2 - line drivers (one set per row and per column)", loc="right", fontsize=12)

        def fet(kind, x, y, name, gate_label, top_label, bottom, pull):
            F = elm.NFet if kind == "N" else elm.PFet
            q = d.add(F(bulk=True).right().at((x, y)).anchor("drain" if kind == "N" else "source")
                      .label(name, loc="left", ofst=(-0.2, 0), fontsize=9))
            top = q.drain if kind == "N" else q.source
            bot = q.source if kind == "N" else q.drain
            d.add(elm.Line().at(top).up(0.5))
            if top_label == "+5V":
                d.add(elm.Vdd().label("+5V"))
            else:
                d.add(elm.Label().label(top_label, loc="top"))
            if bottom == "GND":
                d.add(elm.Ground().at(bot))
            else:
                d.add(elm.Line().at(bot).down(0.5))
                d.add(elm.Label().label(bottom, loc="bottom"))
            d.add(elm.Line().at(q.gate).right(1.6))
            g = d.here
            d.add(elm.Label().label(gate_label, loc="right", fontsize=9))
            d.add(elm.Resistor().at((g[0] - 0.6, g[1])).down(1.4).label("10k", loc="bottom", fontsize=8))
            d.add(elm.Ground() if pull == "GND" else elm.Label().label("+5V", loc="bottom", fontsize=9))
            return q

        d += elm.Label().at((0, 10.8)).label("Row r", loc="right", fontsize=11)
        fet("N", 1.5, 9.6, "QSr\nAO3400A", "G_RSr\n(SET group)", "SETr", "GND", "GND")
        fet("P", 9.0, 9.6, "QRr\nAO3401A", "G_RRr (active LOW)\n(RESET group)", "+5V", "RSTr", "+5V")
        d += elm.Diode().at((17.0, 7.4)).up(2.2).label("KSr", loc="right", fontsize=9)
        d += elm.Label().at((17.0, 7.4)).label("SETr", loc="bottom", fontsize=9)
        d += elm.Label().at((17.0, 9.6)).label("+5V", loc="top", fontsize=9)
        d += elm.Diode().at((19.5, 7.4)).up(2.2).label("KRr", loc="right", fontsize=9)
        d += elm.Label().at((19.5, 7.4)).label("GND", loc="bottom", fontsize=9)
        d += elm.Label().at((19.5, 9.6)).label("RSTr", loc="top", fontsize=9)

        d += elm.Label().at((0, 5.0)).label("Column c (half bridge)", loc="right", fontsize=11)
        fet("P", 1.5, 3.6, "QHc\nAO3401A", "G_CHc (active LOW)\n(SET group)", "+5V", "COLc", "+5V")
        fet("N", 9.0, 3.6, "QLc\nAO3400A", "G_CLc\n(RESET group)", "COLc", "GND", "GND")
        d += elm.Label().at((0, -1.2)).label(
            "QHc drain and QLc drain both connect to the COLc bus.\n"
            "Gate pull resistors (10 k) hold every switch OFF whenever the 74HC595 outputs are disabled (/OE high).\n"
            "Clamp diodes return the coil's turn-off energy to the 5 V rail; MOSFET body diodes clamp the column ends.\n"
            "SET-group and RESET-group switches sit on different 595s with separate /OE, so QHc and QLc are never on together.",
            loc="right", fontsize=10)
    save(d, "2_drivers")


# ---------------------------------------------------------------- sheet 3: logic
def control():
    with schemdraw.Drawing(show=False) as d:
        d.config(unit=1.6)
        d += elm.Label().at((0, 12)).label("Sheet 3 - chain input, safety gating, shift registers, connectors", loc="right", fontsize=12)
        sig = ["DATA", "CLK", "LATCH", "POL", "PULSE"]
        for i, s in enumerate(sig):
            y = 10.5 - 1.2 * i
            d += elm.Label().at((0, y)).label(f"J1.{[3, 4, 5, 6, 7][i]} {s}_IN", loc="left", fontsize=9)
            d += elm.Line().at((0, y)).right(0.8)
            b = d.add(logic.Buf().right().label(f"UB{i + 1}", loc="top", fontsize=8))
            d += elm.Line().right(0.6)
            d += elm.Label().label(f"{s}_B", loc="right", fontsize=9)
        d += elm.Label().at((0, 3.6)).label("UB1-UB6: 74AHCT1G125 (TTL in: 3.3 V ESP32 -> 5 V). 100 k pull-downs on every _IN (10 k on PULSE_IN:\n"
            "it holds PULSE low while the ESP32 boots).\n"
                                            "UB6 re-drives the last register's Q7S to J2 DATA_OUT; 47 R series on all J2 outputs.", loc="right", fontsize=9)
        # gating
        d += elm.Label().at((7.5, 10.9)).label("74HC132 (Schmitt NAND)", loc="right", fontsize=10)
        n1 = d.add(logic.Nand(inputs=2).at((8, 9.9)).right().label("A", loc="top", fontsize=8))
        d += elm.Label().at(n1.in1).label("POL_B", loc="left", fontsize=9)
        d += elm.Label().at(n1.out).label("NOTPOL", loc="right", fontsize=9)
        n2 = d.add(logic.Nand(inputs=2).at((8, 8.2)).right().label("B", loc="top", fontsize=8))
        d += elm.Label().at(n2.in1).label("PULSE_LIM", loc="left", fontsize=9)
        d += elm.Label().at(n2.in2).label("POL_B", loc="left", fontsize=9)
        d += elm.Label().at(n2.out).label("/OE_SET -> " + ", ".join(SET_REGS), loc="right", fontsize=9)
        n3 = d.add(logic.Nand(inputs=2).at((8, 6.5)).right().label("C", loc="top", fontsize=8))
        d += elm.Label().at(n3.in1).label("PULSE_LIM", loc="left", fontsize=9)
        d += elm.Label().at(n3.in2).label("NOTPOL", loc="left", fontsize=9)
        d += elm.Label().at(n3.out).label("/OE_RST -> " + ", ".join(RST_REGS), loc="right", fontsize=9)
        # limiter
        d += elm.Line().at((8.6, 4.9)).left(0.5)
        d += elm.Label().label("PULSE_B", loc="left", fontsize=9)
        d += elm.Resistor().at((8.6, 4.9)).right(1.4).label("220", loc="top", fontsize=9)
        d += elm.Capacitor().at((10, 4.9)).right().label("1 uF", loc="top", fontsize=9)
        lim = d.here
        d += elm.Dot()
        d += elm.Line().right(0.8)
        d += elm.Label().label("PULSE_LIM", loc="right", fontsize=9)
        d += elm.Resistor().at(lim).down(1.4).label("100 k", loc="bottom", fontsize=9)
        d += elm.Ground()
        d += elm.Label().at((9.5, 1.8)).label("PULSE stuck high -> PULSE_LIM decays below the Schmitt threshold\n"
                                            "in 55-190 ms and both /OE go high: coils cannot stay on (hardware limiter).\n"
                                            "DLIM (Schottky) clamps PULSE_LIM at -0.3 V when PULSE falls.", loc="right", fontsize=9)
        # registers
        d += elm.Label().at((0, -0.6)).label(
            "U1..U8: 74HC595 chain (16x16). DATA_B -> U1.SER -> ... -> U8.Q7S. Shared CLK_B, LATCH_B. /SRCLR tied high.\n"
            "  " + " | ".join(REG_ROLES) + "\n"
            "  (chained in board order from the control corner; frame bit b -> U(b//8+1).Q(b%8)).\n"
            "J1/J2 (2x4, 2.54 mm): 1 +5V | 2 GND | 3 DATA | 4 CLK | 5 LATCH | 6 POL | 7 PULSE | 8 GND.  J3: 5 V power in (screw terminal).\n"
            "C1 1000 uF bulk at J3; a 100 nF within 2 mm of every IC's VCC pin (CU, CB, CG1); 10 uF per 64 pixels\n"
            "plus CL2 (10 uF) at the buffer cluster. 220 R (RLS1) limits the buffer's current into the 1 uF.", loc="right", fontsize=9)
    save(d, "3_control")


if __name__ == "__main__":
    matrix(); drivers(); control()
    print("schematics written to", os.path.abspath(OUT))
