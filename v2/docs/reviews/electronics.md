Status: done
Checked so far (run 2 added: CPL rotations and centroids, basic/extended classes, mounting-hole copper, part ratings at 1 mH / 470 / 330 µH, via current, decoupling and bulk, chain timing, diode leakage, hand-soldered coil orientation): netlist vs circuit.py on both boards (0 mismatches), DRC re-run on both boards, plane fills, track widths of the coil-current nets, connector pinouts and back labels, firmware bit map (check_bitmap.py passes, 17 host tests pass), LCSC numbers (web search; lcsc.com/jlcpcb.com not reachable directly), pulse-limiter timing, matrix sneak paths and flyback paths, gate-hold impedance, supply/fuse budget.

# Electronics review (commit afd3f60; electronics unchanged at 609a281)

## Findings (ranked)

### 1. Row and column drivers reach their buses through 0.15 mm tracks
- **Severity:** major (with the 470/330 µH fallback coils it's a blocker)
- **Where:** both boards, every `SET*`, `RST*`, `COL*` net between the MOSFET drain (QS/QR/QH/QL pin 3), the clamp diode (KS/KR) and the first matrix pad. `gen/finish_router.py:32`: `NET_WIDTH` widens only `+5V`, so the A* router routes these nets as 0.15 mm signals.
- **Evidence:** pcbnew dump of 4x4 `SET0`: QS00.3 -> KS00.2 -> DS0000.1 is ~5.6 mm of 0.15 mm F.Cu, and that is the only copper between the FET and the locked 0.8 mm bus (which starts at DS0000.1, x=8.85). RST0, SET9 and RST9 on the 16x16 look the same, and COL0 on the 4x4 runs ~10 mm of 0.15 mm from QL00 to L0300. A row line carries every coil of a pulse (max_per_module 4): 3.2 A at 1 mH, 6.9 A at 470 µH, 8.1 A at 330 µH (from the firmware's own coil_amps, under the 85 % x 10 A budget). For a 0.15 mm x 35 µm track, the adiabatic temperature rise is 2.9 K/A² per 16 ms pulse: +30 K at 1 mH and +140-190 K at 470/330 µH. Onderdonk's fusing current is ~12 A at 16 ms and ~4.6 A at 110 ms (the limiter's worst-case cut-off). R ≈ 18 mΩ. The README's "coil pulses never run through thin tracks" isn't true for these links.
- **Fix:** route these nets wide. Either add `SET\d+|RST\d+|COL\d+` to `NET_WIDTH` (e.g. [0.8, 0.5, 0.4]), or better, pre-route the fixed driver -> clamp -> bus link as locked 0.8 mm copper in `make_pcb.py` next to the matrix pre-route (the driver offsets are fixed per cell).
- **Cost:** no parts. Re-run the generator: ~2 min for the 4x4, ~4 h for the 16x16.

### 2. 16x16 row and column buses lose 0.5-1.5 V at the far end; Stage 1 can't show it
- **Severity:** major for the module (Stage 2), invisible on the 4x4
- **Where:** `gen/make_pcb.py:35` `W_BUS = 0.8` (row SET/RST buses, F.Cu) and `:446` the 0.6 mm column bus (B.Cu). Each bus is 225 mm long on the 16x16 and is driven from one end only (pinwheel).
- **Evidence:** 1 oz outer copper: row bus 0.61 Ω/m x 0.225 m = 0.14 Ω; column bus 0.82 Ω/m x 0.225 = 0.18 Ω. With 4 coils in the far columns of a row, the coil at the far corner loses about 0.39 V (row) + 0.15 V (column) + 0.06 V (finding 1) at 1 mH, so it gets ~0.70 A instead of ~0.81 A (-13 %). At 470 µH (6.9 A per row) it loses ~1.3 V (-25 %), at 330 µH ~1.5 V (-30 %). On the 4x4 (45 mm buses) the loss is ~0.1 V (-2 %), so the Stage 1 hard-flip margins (1.5, 1.12) overstate the module's far-corner dots. Pulse-width trims don't help: the hard flip needs ampere-turns.
- **Fix:** widen the buses to what fits. The SET_r and RST_r-1 buses sit 2.2 mm apart between diode rows that leave ~4.2 mm, so ~1.4 mm each roughly halves the row loss. Lower `max_per_module` (2) if Stage 0 picks 470/330 µH. Add a Stage 2 test: hard flip on the dot farthest from both drivers with 4 coils per pulse.
- **Cost:** generator constants plus a 16x16 re-route (~4 h). No parts.

### 3. Off-group MOSFET gates are held only by 100 kΩ: Miller turn-on at every pulse edge, and a ~100 µs overlap window
- **Severity:** minor-to-major (analysis only, no scope; medium confidence). The fix costs nothing.
- **Where:** RH/RL/RR/RS (`circuit.py:141-151`), 100 k pulls. The other group's 595 outputs are tri-stated by /OE during a pulse.
- **Evidence:** AO3400A (AOS datasheet): Qgd 1.8 nC, Ciss 630 pF, Vth 0.65/1.05/1.45 V. At a SET pulse, QH_c pulls COL_c from ~0 to 5 V within tens of ns while QL_c's gate floats on 100 k. The drain step injects ~1.0-1.3 nC into ~0.6 nF, so QL's gate rises ~1.7-2 V, above Vth, and QL conducts amps with only QH in series. It discharges with τ = 100 k x ~0.68 nF ≈ 68 µs, so the shoot-through lasts tens of µs, once per driven column on every pulse. The same happens to QS_r at a RESET pulse (SET_r rises through DR/DS, so the path runs through two diodes) and to QH_c when COL_c had floated high. Separately, decision 9's "no shoot-through even with buggy firmware" holds only at logic level: if POL flips while PULSE is high, the outgoing group goes Hi-Z and decays over ~100 µs while the incoming group turns on in ns. The end-of-pulse turn-off (Hi-Z, then 100 k) likewise spends ~100-200 µs in the linear region.
- **Fix:** change all 64 (16x16) / 16 (4x4) gate pulls and RP1-RP4 from 100 k to 10 k (C25804, already on the BOM). τ falls to ~7 µs, so these events are ~10x shorter, and the 100 k BOM line disappears. The 595 load is 0.5 mA per "on" gate.
- **Cost:** $0. A value change in `circuit.py`; no re-route (same footprint).

### 4. The pulse limiter's real cut-off is 30-120 ms, but the firmware allows pulses up to 60 ms
- **Severity:** minor
- **Where:** RLIM1 68 k / CL1 1 µF (C15849 = Samsung CL10A105KB8NNNC, 50 V X5R ±10 %); `fhx_calibration.h:23` `max_us = 60000 // keep below the hardware limiter (~70 ms)`; `fliphex_common.yaml` pulse-width slider max 40 ms, trims up to 250 %.
- **Evidence:** The 74HC132's VT- at 4.5 V is 0.9/1.67/2.2 V (Nexperia). The pulse starts at ~4.8 V after DLIM1's reset. C is 0.65-1.1 µF (tolerance, X5R temperature and bias), so τ = 44-75 ms, and t = τ·ln(4.8/VT-) = **~30 ms min, ~64 ms typ, ~118 ms max**. On a low-end board, a 40 ms test pulse (test 1.4) or a trimmed 30-60 ms pulse is cut silently. Also stale: the BOM comment says "25V" and "test 2.2 measures the limiter time", but the part is 50 V, the test is now 1.10, and a multimeter can't time it. RLS1's comment says it limits the charging current at the rising edge; it really limits the clamp current through DLIM1 at the falling edge (up to (5-0.3)/220 ≈ 21 mA after a stuck pulse, ~4 mA normally). The part is right; only the comment is wrong.
- **Fix:** `max_us = 28000` and a 28 ms slider maximum (pulses are 12-20 ms anyway); write "30-120 ms" in README/circuit.py. Don't lengthen the RC: finding 1 makes long stuck pulses worse.
- **Cost:** $0 (firmware constants and text).

### 5. With 470/330 µH coils the firmware's budget (supply_amps 10) exceeds the 5 A inline fuse
- **Severity:** minor (only matters for the fallback coils)
- **Where:** `fliphex_block4x4.yaml` / `fliphex_common.yaml` `supply_amps: "10"`; README power rules (5 A fuse).
- **Evidence:** `coil_amps = (5-0.45)/(R+0.25)`: 330 µH (2.0 Ω) gives 2.02 A, and 4 per pulse = 8.1 A < 8.5 A, so the firmware allows it. 470 µH gives 4 x 1.72 = 6.9 A. Either repeats at ~90 % duty (16 ms on, 1.5 ms gap) through a 5 A fast fuse during a full-frame update; long animations will blow it. With 1 mH (3.2 A) it's fine.
- **Fix:** document `supply_amps` = the smaller of the supply and the fuse rating ("5" with the 5 A fuse), or fuse at 10 A if the barrel jack/leads are rated for it.
- **Cost:** $0.

### 6. J1/J2 pin 1 carry +5V between boards for no function (simplification)
- **Severity:** simplification / minor
- **Where:** `circuit.py:46` `HDR_PINS = {1: "+5V", ...}`.
- **Evidence:** The ESP32 must not use J1 pin 1 (decision 28), and every module has its own J3 feed. So pin 1 only puts a 28 AWG ribbon wire and one Dupont contact in parallel with the 16 AWG harness: if a module's J3 lead comes loose, that module's whole pulse current (3-8 A) runs through it. It is also the one wire in a full 8-way cable that can back-feed the ESP32's 5 V pin.
- **Fix:** make pin 1 NC on both headers (`HDR_PINS[1] = "NC_..."`). The "leave J1 pin 1 unconnected" wiring rule then goes away, and a straight 8-way cable is safe.
- **Cost:** $0; 16x16 THT pads only lose their plane connection, so the router barely changes.

### 7. The 74HC595 is an extended part, but JLC has the SOIC-16 version as a basic part
- **Severity:** improvement (cost)
- **Where:** `circuit.py` LCSC["595"] = C5948 (74HC595PW,118 TSSOP-16, extended).
- **Evidence:** JLCPCB's parts library tags C5947 (Nexperia 74HC595D,118, SOIC-16) as Basic (jlcpcb.com/partdetail/C5947 and its shift-register category page, web search; not checked live). Each extended line costs ~$3 per order, and there are ~5 per order today (coil, 595, 132, buffer).
- **Fix:** switch the 4x4 to C5947 / `Package_SO:SOIC-16_3.9x9.9mm_P1.27mm` if the 595s still fit (they sit in the cell area at ~15 mm pitch; SOIC is 9.9 x 6 mm vs 5 x 6.4 mm). On the 16x16, only if the re-route for finding 1/2 happens anyway. Re-check the class at order time (JLC moves parts between classes).
- **Cost:** saves ~$3 per order (~$3-10 over the project); costs a re-layout, so take it only alongside finding 1. Confidence: medium (class from search results).

### 8. Hand-soldered coils (`_no_coils` path) have no way to set their polarity
- **Severity:** minor
- **Where:** `plan/stage-1-board.md` §3 step 2 ("all turned the same way (match any marking on the coils)"); README check 2.
- **Evidence:** A drum coil's field direction depends on which terminal is the winding start. CD54 parts are symmetric two-terminal parts that usually carry no polarity mark, so a coil soldered 180° round gives a dot that SET turns OFF. The factory places from tape and keeps them consistent; by hand it's a coin toss for each of the 16. The firmware has only a display-wide `invert`, no per-dot one. Test 1.9 would show it only after rotors are fitted, and the fix is a re-solder under the frame.
- **Fix:** add a step before fitting the frame: keep the coils in their tape orientation while placing (the tape pocket orientation is the reference), then power up and `test_pixel` ON each dot with a marked loose disc magnet on the coil; any coil that pushes the magnet the other way gets turned round. 
- **Cost:** $0, 10 min. Confidence: medium (depends on whether the DMBJ part is marked).

## Checked and fine
- Netlist on both PCBs matches `circuit.build()` pad for pad (0 mismatches; only the M3 holes are extra).
- KiCad DRC (pcbnew WriteDRCReport, KiCad 7.0.11): 0 unconnected, 0 clearance. 4x4: 134 lib_footprint_issues, 6 starved_thermal, 2 silk_edge. 16x16: 199 + 8. Same as the README; all benign (each starved pad also has its own plane via).
- GND (In1) and +5V (In2) planes are each one island; the THT pads (J3, C1, J1/J2) connect to them fully.
- check_bitmap.py: "bit maps and netlist match"; firmware host tests 17/17.
- Matrix logic: ON current runs COL -> L -> DS -> SET and OFF runs RST -> DR -> L -> COL. D_SOD-123 pin 1 = cathode, so DS/DR/KS/KR/DLIM1 have the intended orientation. With one row and several columns per pulse, every path through 2+ coils needs a reverse-biased diode or a line below GND/above +5V: no sneak path.
- Flyback: SET end via QL body diode + KS to +5V; RESET end via KR + QH body diode; staged release freewheels through the same diodes (L/R ≈ 0.2 ms, negligible).
- Gate levels: the 595 at 5 V swings the P-FET gates 0/5 V against a +5V source (Vgs -5 V on) and the N-FET gates 0/5 V. AHCT VIH 2.0 V accepts ESP32 3.3 V.
- Power-up / ESP32 absent: 10 k pulls PULSE_IN low, so PULSE_LIM is low and both /OE are high (Hi-Z, gates held off). An internal ESP32 pull-up (~45 k) would still give < 0.8 V. DLIM1 resets CL1 within ~1 ms of each falling edge.
- Pinouts: 74HC595 (Q0=15, Q1-7=1-7, Q7S=9, /MR=10 tied high, /OE=13), 74HC132 (gate D inputs grounded), 74AHCT1G125 SOT-23-5 (1 /OE grounded, 2 A, 3 GND, 4 Y, 5 VCC), AO3400A/AO3401A (1 G, 2 S, 3 D).
- J1/J2 pin order matches README and `fliphex.yaml` (GPIO11 DATA, 12 CLK, 10 LATCH, 13 POL, 14 PULSE); back labels per pin, J3 +5V/GND labels and C1's + mark present.
- LCSC numbers: C2826674 = DMBJ CD54-102M 1 mH 5.5 Ω (rated 150 mA), C8598 B5819W, C20917 AO3400A, C15127 AO3401A, C5948 74HC595PW,118 (extended), C8135 74HC132PW,118, C52140417 MDD 74AHCT1G125GV (alt. C12494 Nexperia), C15849 1 µF 50 V X5R, C23231 68 k, C23182 47 Ω, C22962 220 Ω (0603WAF2200T5E). Extended lines: coil, 595, 132, buffer (4 x $3 fee).
- `_no_coils` BOM/CPL differ from the full set only by the 16 coil lines.
- CPL: centroids are footprint origins (L_CD54 origin is the body centre); `fab.py` adds 180 to SOT-23 / SOT-23-5 and 270 to TSSOP, nothing to SOD-123. Published correction tables disagree for SOT-23 (Bouni's kicad-jlcpcb-tools +180, matthewlai's JLCKicadTools -90), so README check 2 (inspect every package in JLC's preview) is the right safeguard; no change. DS at 0 and DR at 180 match their netlist pin order.
- Basic parts: AO3400A, AO3401A, B5819W, all 0603/0805 passives. Extended: coil, 595 (see 7), 132 (no basic 74HC132 found), buffer. C12494 is the Nexperia 74AHCT1G125GV,125 in SOT-753 (= SOT-23-5), a valid alternative.
- Mounting holes (4x4: 3, 16x16: 9; 3.2 mm NPTH): the nearest copper is 2.5 mm from centre on B.Cu, so an M3 head (r 2.75 mm) sits on mask over one column bus. Each hole sees one net on the back, and the screw goes into plastic, so even scratched mask can't short two nets.
- Part ratings at 1 mH (row FET 3.2 A, AO3401A ~55 mΩ: 0.18 V, 0.6 W for 16 ms; IDM 30 A) are comfortable; at 330 µH (8 A, ~3.6 W per pulse) still within IDM and SOT-23 transient limits but adds ~0.3 V to finding 2. B5819W: 0.8-2 A pulses against IFSM 25 A.
- One 0.3 mm via per FET source: barrel ~0.019 mm² copper, 13x a 0.15 mm track: ~0.2 K/A² per 16 ms pulse (+2 K at 3.2 A, +14 K at 8 A).
- Decoupling: 100 nF at every chip, 10 µF x2-5 plus CL2 at the logic, 1000 µF 10 V bulk on 5 V: adequate with the supply carrying the pulse.
- Chain timing: DATA reaches the next 595 ~20 ns (typ) after the CLK edge it's sampled on (Q7S tpd + 2 buffers vs 1 buffer); HC595 hold 3 ns. Each module re-times, so no accumulation over 15 modules.
- Reverse leakage of the B5819W (tens of µA at 5 V, 25 °C) into unselected coils is far below any flip current.
