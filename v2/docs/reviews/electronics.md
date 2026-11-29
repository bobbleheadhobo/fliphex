Status: in progress
Note: the shared-checkout path (/home/user/fliphex/v2/docs/reviews/electronics.md) is blocked for this worktree-isolated agent, so this file is the worktree copy.
Checked so far: netlist vs circuit.py on both boards (0 mismatches), DRC re-run on both boards, plane fills, track widths of the coil-current nets, connector pinouts and back labels, firmware bit map (check_bitmap.py passes, 17 host tests pass), LCSC numbers (web search; lcsc.com/jlcpcb.com not reachable directly), pulse-limiter timing, matrix sneak paths and flyback paths.

# Electronics review (commit afd3f60)

## Findings (ranked)

### 1. Row and column drivers reach their buses through 0.15 mm tracks
- **Severity:** major (with the 470/330 µH fallback coils it's a blocker)
- **Where:** both boards, every `SET*`, `RST*`, `COL*` net between the MOSFET drain (QS/QR/QH/QL pin 3), the clamp diode (KS/KR) and the first matrix pad. `gen/finish_router.py:32`: `NET_WIDTH` widens only `+5V`, so the A* router routes these nets as 0.15 mm signals.
- **Evidence:** pcbnew dump of 4x4 `SET0`: QS00.3 -> KS00.2 -> DS0000.1 is ~5.6 mm of 0.15 mm F.Cu, and that is the only copper between the FET and the locked 0.8 mm bus (which starts at DS0000.1, x=8.85). RST0, SET9 and RST9 on the 16x16 look the same, and COL0 on the 4x4 runs ~10 mm of 0.15 mm from QL00 to L0300. A row line carries every coil of a pulse (max_per_module 4): 3.2 A at 1 mH, 6-6.7 A at 470 µH, ~8 A at 330 µH (85 % budget of 10 A). For a 0.15 mm x 35 µm track, the adiabatic temperature rise is 2.9 K/A² per 16 ms pulse: +30 K at 1 mH and +105-185 K at 470/330 µH. Onderdonk's fusing current is 12 A at 16 ms and 4.6 A at 110 ms (the limiter's worst-case cut-off). R = 18 mΩ, so 0.15 V is lost at 8 A. The README's "coil pulses never run through thin tracks" isn't true for these links.
- **Fix:** route these nets wide. Either add `SET\d+|RST\d+|COL\d+` to `NET_WIDTH` (e.g. [0.8, 0.5, 0.4]), or better, pre-route the fixed driver -> clamp -> bus link as locked 0.8 mm copper in `make_pcb.py` next to the matrix pre-route (the driver offsets are fixed per cell).
- **Cost:** no parts. Re-run the generator: ~2 min for the 4x4, ~4 h for the 16x16.

## Checked and fine
- Netlist on both PCBs matches `circuit.build()` pad for pad (0 mismatches; only the M3 holes are extra).
- KiCad DRC (pcbnew WriteDRCReport, KiCad 7.0.11): 0 unconnected, 0 clearance. 4x4: 134 lib_footprint_issues, 6 starved_thermal, 2 silk_edge. 16x16: 199 + 8. Same as the README.
- GND (In1) and +5V (In2) planes are each one island; the THT pads (J3, C1, J1/J2) connect to them fully.
- check_bitmap.py: "bit maps and netlist match"; firmware host tests 17/17.
