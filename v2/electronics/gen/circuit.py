"""FlipFlaps module circuit, parametric in rows x cols (pure Python, no KiCad).

Electrical design (see electronics/README.md for the schematic):
  * pixel (r,c): coil L between COL_c and node N_r_c;
      D_set  N_r_c -> SET_r   (anode at N)
      D_rst  RST_r -> N_r_c   (anode at RST)
  * SET pulse : COL_c high (P-FET) + SET_r low (N-FET)  -> pixel turns ON
    RESET pulse: RST_r high (P-FET) + COL_c low (N-FET) -> pixel turns OFF
  * 74HC595 chain, two groups with separate /OE so a SET-group and a
    RESET-group switch can never be on together (no shoot-through):
      SET group  : COL_H[0..C-1], ROW_SET[0..R-1]
      RESET group: COL_L[0..C-1], ROW_RST[0..R-1]
    P-FET gates are ACTIVE LOW (firmware encoder sets their bits to 1 when off).
  * /OE_SET = NAND(PULSE_LIM, POL), /OE_RST = NAND(PULSE_LIM, NOT POL)
    in one 74HC132; PULSE_LIM is PULSE through a 1 uF / 100 k high-pass, so a
    stuck PULSE line times out after 55-190 ms (coil protection; the spread is
    the 74HC132's threshold and the capacitor's tolerance and bias derating).
    The firmware never asks for more than 40 ms, so the limiter only ever cuts
    a stuck pulse.
  * Inputs buffered by 74AHCT1G125 (3.3 V in, 5 V out); DATA_OUT is buffered
    too, so every module re-drives the chain.
Bit numbering MUST match firmware/esphome/components/flipflaps/ffl_layout.cpp module_type_flipflaps():
frame bit b -> register b//8 (0 = first after DATA in), output Q(b%8).
"""
import math

LCSC = {
    # value: (footprint, LCSC part, description)   -- re-check stock/price before ordering
    "coil": ("fliphex:L_CD54", "C2826674", "CD54-102M 1mH 5.5R unshielded drum (DMBJ)"),
    "schottky": ("Diode_SMD:D_SOD-123", "C8598", "B5819W SL 1A 40V Schottky SOD-123"),
    "nfet": ("Package_TO_SOT_SMD:SOT-23", "C20917", "AO3400A N-MOSFET 30V 5.7A SOT-23"),
    "pfet": ("Package_TO_SOT_SMD:SOT-23", "C15127", "AO3401A P-MOSFET -30V -4A SOT-23"),
    "595": ("Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "C5948", "74HC595PW,118 TSSOP-16 shift register (Nexperia)"),
    "132": ("Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "C8135", "74HC132PW,118 TSSOP-14 quad Schmitt NAND (Nexperia)"),
    "buf": ("Package_TO_SOT_SMD:SOT-23-5", "C52140417", "74AHCT1G125GV SOT-23-5 buffer, TTL in (MDD; alt. Nexperia C12494)"),
    "r100k": ("Resistor_SMD:R_0603_1608Metric", "C25803", "100k 0603"),
    "r10k": ("Resistor_SMD:R_0603_1608Metric", "C25804", "10k 1% 0603 UNI-ROYAL 0603WAF1002T5E (JLC basic)"),
    "r47": ("Resistor_SMD:R_0603_1608Metric", "C23182", "47R 1% 0603 UNI-ROYAL 0603WAF470JT5E (JLC basic)"),
    "r220": ("Resistor_SMD:R_0603_1608Metric", "C22962", "220R 1% 0603 UNI-ROYAL 0603WAF2200T5E (JLC basic)"),
    "c100n": ("Capacitor_SMD:C_0603_1608Metric", "C14663", "100nF 0603 X7R"),
    "c1u": ("Capacitor_SMD:C_0603_1608Metric", "C15849", "1uF 0603 X5R (the limiter's timing capacitor; up to ~35 % less at 5 V bias)"),
    "c10u": ("Capacitor_SMD:C_0805_2012Metric", "C15850", "10uF 0805 X5R"),
    "cbulk": ("Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "hand", "1000uF 10V radial 8mm (hand solder, back)"),
    "hdr": ("Connector_PinHeader_2.54mm:PinHeader_2x04_P2.54mm_Vertical", "hand", "2x4 pin header (hand solder, back)"),
    "term": ("TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "hand", "2-pin 5.08 mm screw terminal (KF301-2P)"),
    "hole": ("MountingHole:MountingHole_3.2mm_M3", None, "M3 hole"),
}
HDR_PINS = {1: "+5V", 2: "GND", 3: "{DATA}", 4: "{CLK}", 5: "{LATCH}", 6: "{POL}", 7: "{PULSE}", 8: "GND"}


class Part:
    def __init__(self, ref, kind, pins, pos=None, rot=0.0, side="F", group=None):
        self.ref, self.kind, self.pins = ref, kind, pins
        self.pos, self.rot, self.side, self.group = pos, rot, side, group

    @property
    def footprint(self):
        return LCSC[self.kind][0]


def pinwheel(rows, cols):
    """Large boards spread the drivers over all four edges (two line groups
    of 8 per side), small ones keep rows on the left and columns at the bottom.
    MUST match firmware/esphome/components/flipflaps/ffl_layout.cpp."""
    return rows >= 16 and cols >= 16


def shift_bits(rows, cols):
    """Bit index (within the module frame) of every driver line.
    MUST match firmware/esphome/components/flipflaps/ffl_layout.cpp module_type_flipflaps().

    The registers are chained in board order so that the chain and the
    control bus follow the edges instead of zig-zagging across the board;
    SET and RESET (H and L) registers of a line group sit side by side.
    Small boards: row registers up the left edge (bottom rows first), then
    column registers along the bottom edge. Large boards (pinwheel): once
    around the board, bottom -> right -> top -> left. Register k holds frame
    bits 8k..8k+7."""
    cr, rr = math.ceil(cols / 8), math.ceil(rows / 8)
    regs = []
    if pinwheel(rows, cols):
        # large boards: the drivers sit on all four edges (see make_pcb.plan):
        # columns 0..C/2 on the bottom, rows R/2..R on the right, columns C/2..C
        # on the top, rows 0..R/2 on the left. The chain runs once around.
        ch, rh = cr // 2, rr // 2
        for g in range(ch):
            regs += [("col_h", 8 * g), ("col_l", 8 * g)]
        for g in range(rh, rr):
            regs += [("row_set", 8 * g), ("row_rst", 8 * g)]
        for g in range(ch, cr):
            regs += [("col_h", 8 * g), ("col_l", 8 * g)]
        for g in range(rh):
            regs += [("row_set", 8 * g), ("row_rst", 8 * g)]
    else:
        for g in reversed(range(rr)):
            regs += [("row_set", 8 * g), ("row_rst", 8 * g)]
        for g in range(cr):
            regs += [("col_h", 8 * g), ("col_l", 8 * g)]
    n = {"row_set": rows, "row_rst": rows, "col_h": cols, "col_l": cols}
    bits = {k: [0] * n[k] for k in n}
    for k, (kind, first) in enumerate(regs):
        for q in range(8):
            if first + q < n[kind]:
                bits[kind][first + q] = 8 * k + q
    return dict(per_group=cr + rr, col_regs=cr, row_regs=rr, regs=regs, **bits)


def build(rows, cols):
    """Return (parts, nets, info). Positions are filled in by make_pcb.plan()."""
    parts = []
    B = shift_bits(rows, cols)
    n_regs = 2 * B["per_group"]
    # ---- pixels
    for r in range(rows):
        for c in range(cols):
            n = f"N_{r}_{c}"
            parts.append(Part(f"L{r:02d}{c:02d}", "coil", {1: f"COL{c}", 2: n}, group=("pix", r, c)))
            parts.append(Part(f"DS{r:02d}{c:02d}", "schottky", {1: f"SET{r}", 2: n}, group=("pix", r, c)))
            parts.append(Part(f"DR{r:02d}{c:02d}", "schottky", {1: n, 2: f"RST{r}"}, group=("pix", r, c)))
    # ---- 74HC595 chain
    bitnet = {}
    for c in range(cols):
        bitnet[B["col_h"][c]] = f"G_CH{c}"
        bitnet[B["col_l"][c]] = f"G_CL{c}"
    for r in range(rows):
        bitnet[B["row_set"][r]] = f"G_RS{r}"
        bitnet[B["row_rst"][r]] = f"G_RR{r}"
    qpin = {0: 15, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7}   # 74HC595: Q0..Q7 pins
    for k in range(n_regs):
        ser = "DATA_B" if k == 0 else f"SER{k}"
        q7s = f"SER{k + 1}" if k < n_regs - 1 else "Q7S_LAST"
        oe = "OE_SET_N" if B["regs"][k][0] in ("row_set", "col_h") else "OE_RST_N"
        pins = {8: "GND", 16: "+5V", 10: "+5V", 11: "CLK_B", 12: "LATCH_B", 13: oe, 14: ser, 9: q7s}
        for q in range(8):
            pins[qpin[q]] = bitnet.get(k * 8 + q, f"NC_U{k}_Q{q}")
        parts.append(Part(f"U{k + 1}", "595", pins, group=("reg", k)))
        parts.append(Part(f"CU{k + 1}", "c100n", {1: "+5V", 2: "GND"}, group=("reg", k)))
    # ---- row drivers
    for r in range(rows):
        g = ("row", r)
        parts.append(Part(f"QS{r:02d}", "nfet", {1: f"G_RS{r}", 2: "GND", 3: f"SET{r}"}, group=g))
        parts.append(Part(f"QR{r:02d}", "pfet", {1: f"G_RR{r}", 2: "+5V", 3: f"RST{r}"}, group=g))
        # 10 k gate pulls: they hold a switch off while its 74HC595 output is
        # disabled, and they must sink the Miller kick from the drain step when
        # the other group switches (100 k let a floating gate rise above Vth)
        parts.append(Part(f"RS{r:02d}", "r10k", {1: f"G_RS{r}", 2: "GND"}, group=g))
        parts.append(Part(f"RR{r:02d}", "r10k", {1: f"G_RR{r}", 2: "+5V"}, group=g))
        parts.append(Part(f"KS{r:02d}", "schottky", {1: "+5V", 2: f"SET{r}"}, group=g))     # clamp SET -> +5V
        parts.append(Part(f"KR{r:02d}", "schottky", {1: f"RST{r}", 2: "GND"}, group=g))     # clamp GND -> RST
    # ---- column drivers
    for c in range(cols):
        g = ("col", c)
        parts.append(Part(f"QH{c:02d}", "pfet", {1: f"G_CH{c}", 2: "+5V", 3: f"COL{c}"}, group=g))
        parts.append(Part(f"QL{c:02d}", "nfet", {1: f"G_CL{c}", 2: "GND", 3: f"COL{c}"}, group=g))
        parts.append(Part(f"RH{c:02d}", "r10k", {1: f"G_CH{c}", 2: "+5V"}, group=g))
        parts.append(Part(f"RL{c:02d}", "r10k", {1: f"G_CL{c}", 2: "GND"}, group=g))
    # ---- input buffers, gating, limiter
    sig = ["DATA", "CLK", "LATCH", "POL", "PULSE"]
    for i, s in enumerate(sig):
        # 74AHCT1G125 SOT-23-5: 1 /OE, 2 A, 3 GND, 4 Y, 5 VCC
        parts.append(Part(f"UB{i + 1}", "buf", {1: "GND", 2: f"{s}_IN", 3: "GND", 4: f"{s}_B", 5: "+5V"}, group=("buf", i)))
        # PULSE's is 10 k: strong enough to hold PULSE low while the ESP32 boots
        # (its pins float then), so no resistor is needed on the ESP32 side
        parts.append(Part(f"RP{i + 1}", "r10k" if s == "PULSE" else "r100k", {1: f"{s}_IN", 2: "GND"}, group=("buf", i)))
    parts.append(Part("UB6", "buf", {1: "GND", 2: "Q7S_LAST", 3: "GND", 4: "DATA_OB", 5: "+5V"}, group=("buf", 5)))
    for i in range(6):   # 100 nF at every buffer's VCC pin (decoupling: a local charge reservoir)
        parts.append(Part(f"CB{i + 1}", "c100n", {1: "+5V", 2: "GND"}, group=("buf", i)))
    out_sig = {"DATA": "DATA_OB", "CLK": "CLK_B", "LATCH": "LATCH_B", "POL": "POL_B", "PULSE": "PULSE_B"}
    for i, s in enumerate(sig):
        parts.append(Part(f"RO{i + 1}", "r47", {1: out_sig[s], 2: f"{s}_OUT"}, group=("out", i)))
    # 74HC132: gate A (1,2->3) NOTPOL, gate B (4,5->6) OE_SET_N, gate C (9,10->8) OE_RST_N, gate D (12,13->11) unused
    parts.append(Part("UG1", "132", {1: "POL_B", 2: "POL_B", 3: "NOTPOL", 4: "PULSE_LIM", 5: "POL_B", 6: "OE_SET_N",
                                    9: "PULSE_LIM", 10: "NOTPOL", 8: "OE_RST_N", 12: "GND", 13: "GND", 11: "NC_UG_D",
                                    7: "GND", 14: "+5V"}, group=("gate",)))
    parts.append(Part("CG1", "c100n", {1: "+5V", 2: "GND"}, group=("gate",)))
    parts.append(Part("CL2", "c10u", {1: "+5V", 2: "GND"}, group=("lim",)))       # 10 uF for the buffer/gate cluster
    # 220 R in series: the buffer (±25 mA max) would otherwise charge the 1 uF
    # directly at every PULSE edge (~100 mA+)
    parts.append(Part("RLS1", "r220", {1: "PULSE_B", 2: "PULSE_C"}, group=("lim",)))
    parts.append(Part("CL1", "c1u", {1: "PULSE_C", 2: "PULSE_LIM"}, group=("lim",)))
    parts.append(Part("RLIM1", "r100k", {1: "PULSE_LIM", 2: "GND"}, group=("lim",)))
    parts.append(Part("DLIM1", "schottky", {1: "PULSE_LIM", 2: "GND"}, group=("lim",)))
    # ---- connectors, bulk, decoupling
    hin = {p: n.format(DATA="DATA_IN", CLK="CLK_IN", LATCH="LATCH_IN", POL="POL_IN", PULSE="PULSE_IN") for p, n in HDR_PINS.items()}
    hout = {p: n.format(DATA="DATA_OUT", CLK="CLK_OUT", LATCH="LATCH_OUT", POL="POL_OUT", PULSE="PULSE_OUT") for p, n in HDR_PINS.items()}
    # J2 pin 1 is not connected: +5V doesn't pass between boards (each has its own
    # J3 feed), so a loose J3 lead can't pull a module's coil current through a
    # ribbon wire. J1 pin 1 keeps +5V, to power the ESP32 from module 0 later.
    hout[1] = "NC_J2_1"
    parts.append(Part("J1", "hdr", hin, side="B", group=("jin",)))
    parts.append(Part("J2", "hdr", hout, side="B", group=("jout",)))
    parts.append(Part("J3", "term", {1: "+5V", 2: "GND"}, side="B", group=("pwr",)))
    parts.append(Part("C1", "cbulk", {1: "+5V", 2: "GND"}, side="B", group=("bulk",)))
    n10 = max(2, (rows * cols) // 64)
    for i in range(n10):
        parts.append(Part(f"C{10 + i}", "c10u", {1: "+5V", 2: "GND"}, group=("dec", i)))
    nets = sorted({n for p in parts for n in p.pins.values() if not n.startswith("NC_")})
    return parts, nets, dict(bits=B, n_regs=n_regs)
