# Electronics

One **coil board per module** (the PCB *is* the module's back plate). It
carries 256 coils, the diode matrix and its own line drivers. Boards are
daisy-chained by a 5-signal bus, and one **ESP32-S3** (or ESP32-C6) drives the whole chain from
5 GPIOs. Nothing on a module is specific to its position, so you add a module by
plugging it onto the end of the chain and adding one line to the YAML.

- [Architecture](#architecture)
- [Power](#power)
- [Boards and fabrication files](#boards-and-fabrication-files)
- [BOM](#bom-per-16x16-module)
- [Hand soldering vs factory assembly](#hand-soldering-vs-factory-assembly)
- [Wiring the controller](#wiring-the-controller)
- [Regenerating the boards](#regenerating-the-boards)


> The board files (`pcb/*/fliphex_*`) and the footprint library (`lib/fliphex.pretty`) keep the
> project's old name until the boards are regenerated for the flap (decision 42).

## Architecture

```
ESP32-S3 ──DATA,CLK,LATCH,POL,PULSE──▶ [module 0] ──▶ [module 1] ──▶ ... ──▶ [module 14]
  (3.3 V GPIO)                          buffers re-drive every signal (5 V, 47 Ω)
```

**Per pixel** ([sheet 1](schematics/1_matrix.svg)): coil `L` from column line `COLc`
to node `N`, Schottky `DS` from `N` to row line `SETr`, Schottky `DR` from row line
`RSTr` to `N`.

- **ON (white):** COLc high + SETr low. Current flows COL → coil → DS → SET.
- **OFF (black):** RSTr high + COLc low. Current flows RST → DR → coil → COL.
- Undriven lines float. The diodes block every path through two or more coils.
  The firmware's electrical model (`firmware/esphome/components/flipflaps/ffl_electrical.cpp`) checks this
  for every pulse in tests and in the simulator.

**Line drivers** ([sheet 2](schematics/2_drivers.svg)): per row an N-FET (SET) and a
P-FET (RESET) plus two clamp Schottkys. Per column a P/N half bridge. AO3400A /
AO3401A in SOT-23, with 10 k gate pulls that hold everything off. While one group
pulses, the other group's 74HC595 outputs are disabled and its gates hang on these
pulls; at 10 k they also sink the kick a switching drain couples into a gate (at
100 k a gate rose past its threshold for tens of µs: decision 36).

**Control** ([sheet 3](schematics/3_control.svg)):

- **74HC595 chain.** Columns and rows have their own registers, and the SET-group and
  RESET-group switches sit on different chips. On the 16x16 board the drivers sit on
  all four edges ("pinwheel": columns 0-7 bottom, rows 8-15 right, columns 8-15 top,
  rows 0-7 left, each next to its two registers), and the chain runs once around:
  `U1 COL_H0-7 | U2 COL_L0-7 | U3 ROW_SET8-15 | U4 ROW_RST8-15 | U5 COL_H8-15 |
  U6 COL_L8-15 | U7 ROW_SET0-7 | U8 ROW_RST0-7`. (The 4x4 block keeps rows on the left
  and columns at the bottom.) Frame bit `b` is register `b/8`, output `Q(b%8)`. P-FET
  bits are active low. `firmware/tools/check_bitmap.py` checks the firmware's bit map
  against the generator's, and every gate net and /OE in the generated netlist.
- **Shoot-through protection.** `/OE_SET = NAND(PULSE_LIM, POL)` and
  `/OE_RST = NAND(PULSE_LIM, NOT POL)` (one 74HC132), so the high and low switch of a
  column can never be on together.
- **Pulse limiter.** PULSE reaches the gates through 1 µF / 100 kΩ. If the ESP32 hangs
  with PULSE high, the gates time out after 55-190 ms [calc: the 74HC132's threshold
  spread and the capacitor's tolerance and bias derating] and no coil can cook. The
  firmware never asks for more than 40 ms, so the limiter never cuts a real pulse.
- **Buffers.** Six 74AHCT1G125 accept 3.3 V inputs and re-drive 5 V outputs. DATA_OUT
  is buffered too, so the clock-to-data hold margin is the same at every module.

**Pulse sequence** (firmware): shift the frame → latch → set POL → raise PULSE → after
each pixel's width, shift and latch a frame without it (*staged release*, so pixels
in one pulse can have different widths) → drop PULSE → shift an all-off frame →
1.5 ms gap. One pulse drives one row per module: up to `max_per_module` coils, and up
to `max_parallel` across the wall.

## Power

| | |
|---|---|
| Coil current | ~0.79 A per coil with CD54 1 mH (5.5 Ω) at 5 V [calc]; ~1.7 A with the 470 µH fallback |
| Pulse | 12-20 ms per flip [sim]; 50-150 mJ per flip |
| Supply (decision 28) | the owner's **5 V 10 A barrel supply** through a **5 A inline fuse** into J3, from the 4x4 board on. `supply_amps` is the smaller of the supply's and the fuse's rating: **"5"** (decision 36; back-to-back pulses at "10" put 6-7 A through the 5 A fuse). The firmware keeps the coil currents of one pulse under 85 % of `supply_amps`: 5 coils of 1 mH, 2 of 470 µH. A 5 V 3 A USB-C charger also works (`supply_amps: "3"`, plus a USB-C breakout with 5.1 k CC resistors) |
| Wall | the same 5 V 10 A brick and 5 A fuse, 16 AWG pair along each module row into every J3; the current budget, not Coils per pulse, sets the pace (~5 coils per pulse) |
| Logic | the 595s, gate and buffers run from the same 5 V: 1000 µF per board and 10 µF at the buffer cluster. Every chip has its own 100 nF: within 2 mm of its VCC pin on the 4x4 board; on the 16x16 the buffers and gate within 2 mm and the shift registers' 7-9 mm away (turned that way, their outputs can escape the tighter cells), each tied to its pin through the +5V and GND planes |
| Distribution | **every board is 4 layers: In1 = solid GND plane, In2 = solid +5V plane** (decisions 22 and 27); every GND and +5V pad has its own via, and each row and column driver reaches its bus through tracks of 0.3-0.8 mm (only the short stubs onto pads are 0.15 mm). The 225 mm buses of the 16x16 board are 1.2 mm (rows, F.Cu) and 1.0 mm (columns, B.Cu): ~0.4 V lost at the far corner with 4 coils of 1 mH in one pulse [calc] (decision 36). (The first 4x4 board was 2 layers; its +5V tracks dropped ~1 V during a 4-coil pulse, enough to turn on an unselected row) |
| Protection | none on the board against reversed 5 V: check the polarity before connecting, and keep the inline fuse in the lead. J3 is labelled +5V / GND on the back |

## Boards and fabrication files

| board | size | purpose | status |
|---|---|---|---|
| `pcb/block_4x4/` | 60 x 98 mm (cells + 38 mm strip), **4 layers** | Stage 1; fits the "≤100x100" price; same circuit as the module | generated, routed, DRC below |
| `pcb/module_16x16/` | 239.7 x 239.7 mm, **4 layers** | the wall module | generated, routed, DRC below |

Each board folder has the KiCad files (`*.kicad_pcb`, open in KiCad 7+) and `fab/`:
`*_gerbers.zip` (upload to JLCPCB), `*_bom_jlc.csv` + `*_cpl_jlc.csv` (SMT assembly),
`*_hand_solder.csv` (the through-hole parts you solder), and front/back images. The 4x4
board also has `*_bom_jlc_no_coils.csv` + `*_cpl_jlc_no_coils.csv`: the same order with the
16 coil positions left empty, for when Stage 0 (the loose-coil rig) left two coil values
too close to call and you solder one value per board.

<!-- DRC -->
**DRC results** (KiCad 7 `WriteDRCReport`, full text in `pcb/*/fab/drc_report.txt`):

| board | unconnected | copper clearance / shorts | other |
|---|---:|---:|---|
| 4x4 density block | **0** | **0** | 134 `lib_footprint_issues` (no library table in this headless setup), 2 silkscreen-at-edge (the screw terminal overhangs the edge), 6 `starved_thermal` (GND pads with fewer pour spokes; each also has its own via to the GND plane) |
| 16x16 module | **0** | **0** | 199 `lib_footprint_issues` (as above), 11 `starved_thermal` (GND pads with fewer pour spokes; each also has its own via to the GND plane) |

| 4x4 density block (4 layers), front copper | 16x16 module (4 layers), front copper |
|---|---|
| ![4x4 board, front copper](pcb/block_4x4/fab/fliphex_block_front.png) | ![16x16 board, front copper](pcb/module_16x16/fab/fliphex_module_front.png) |
<!-- /DRC -->

**Check before ordering** (things this generator can't verify):

1. The CD54 land pattern (`lib/fliphex.pretty/L_CD54`: 1.8 x 3.6 mm pads, 4.3 mm apart)
   comes from the typical CD54 drawing. Compare it with the datasheet of the exact
   LCSC part you order.
2. In JLCPCB's assembly preview, check the rotation of SOT-23, SOT-23-5 and TSSOP
   parts (pin 1 of each 74HC595 must match the dot on the silkscreen), **every diode's
   cathode band** (a reversed KS/KR clamp shorts +5V to GND through its MOSFET on the
   first pulse; `fab.py` applies no rotation correction to SOD-123), and that all coils
   face the same way (a coil turned 180° flips its dot the wrong way).
3. Every BOM line has an LCSC number from 2025-26 listings (the 74HC132PW,118 is
   C8135, with ~2,000 in stock at one snapshot). Check stock at upload and swap in
   a same-package part if one has run out.
4. JLCPCB's capabilities page lists economic assembly for single boards up to
   470 x 500 mm (panels up to 250 x 250 mm). The 239.7 mm module board fits as a
   single board, so don't panelise it.
5. **Order both boards as 4 layers** (the gerber zips have `In1_Cu` = GND plane and
   `In2_Cu` = +5V plane; JLCPCB's default 4-layer stackup is fine; "tented" vias keep the
   back labels intact). The 4-layer price is the least certain number in the cost model
   (estimated ~$10 per module board, about twice a 2-layer board): get the quote before
   ordering. Minimum track 0.15 mm, via 0.6/0.3 mm, both within JLCPCB's standard
   capabilities.
6. Each P-FET source (+5V) and N-FET source (GND) reaches its plane through one
   0.3 mm via and a ~0.3 mm stub. That is fine for 20 ms pulses of a few amps; if
   Stage 1 shows supply sag at the drivers, a second via per source is a one-line
   change in the generator.
7. The back silkscreen labels J1 **IN** and J2 **OUT** with every header pin's signal,
   and J3's +5V and GND. Plugging the ESP32 into J2 instead of J1 would drive the
   board's 5 V outputs into the ESP32's 3.3 V pins.

## BOM (per 16x16 module)

From `gen/circuit.py`. Prices are snapshots (see `../plan/costs.yaml`) and need a
re-check at order time.

| part | qty | LCSC | ~unit $ | notes |
|---|---:|---|---:|---|
| CD54 drum inductor 1 mH (5.5 Ω), unshielded | 256 | C2826674 (DMBJ CD54-102M) | 0.03 | Stage 0 may switch to 470 µH, same footprint |
| B5819W Schottky 1 A 40 V, SOD-123 | 545 | C8598 | 0.013 | 512 matrix + 32 clamps + 1 limiter |
| AO3400A N-MOSFET SOT-23 | 32 | C20917 | 0.045 | clones ~$0.012 |
| AO3401A P-MOSFET SOT-23 | 32 | C15127 | ~0.045 | |
| 74HC595PW TSSOP-16 (Nexperia) | 8 | C5948 | ~0.08 | |
| 74HC132PW TSSOP-14 | 1 | C8135 | ~0.10 | Schmitt NAND |
| 74AHCT1G125GV SOT-23-5 | 6 | C52140417 (alt. C12494) | ~0.05-0.07 | TTL-threshold buffer |
| 10 k 0603 | 65 | C25804 | 0.001 | 64 gate pulls + the PULSE pull-down |
| 100 k 0603 | 5 | C25803 | 0.001 | the limiter's resistor + 4 input pull-downs |
| 100 nF 0603 / 1 µF 0603 / 10 µF 0805 | 15 / 1 / 5 | C14663 / C15849 / C15850 | 0.002 | a 100 nF at every chip; the 1 µF (X5R) is the pulse limiter's timing capacitor |
| 220 Ω / 47 Ω 0603 | 1 / 5 | C22962 / C23182 (basic) | 0.001 | the 220 Ω limits the buffer's current into the 1 µF |
| 2x4 pin header 2.54 mm | 2 | hand | 0.05 | J1 in, J2 out |
| screw terminal 2-pin 5.08 mm | 1 | hand | 0.06 | J3, 5 V in |
| 1000 µF 10 V radial 8 mm | 1 | hand | 0.06 | C1 |

The 4x4 board uses the same parts: 16 coils, 41 Schottkys, 8 + 8 MOSFETs, 4 x 74HC595,
11 x 100 nF.

## Hand soldering vs factory assembly

| | hand | JLCPCB economic SMT |
|---|---|---|
| Work per module | ~2,150 SMD joints (256 coils, 545 SOD-123, 64 SOT-23, TSSOPs, 0603s): **~7 h** with stencil + hot plate, much longer with an iron | 24 through-hole joints by you (~15 min) |
| Extra tools | stencil, solder paste, hot plate (~$40) | none |
| Cost per module (wall order) | parts + PCB | + ~$3.4 labour + ~$45 per order (setup, stencil, ~5 extended-part fees, shipping) |
| Risk | 545 diodes the right way round, times 15 modules | factory AOI |

**Recommendation:** factory assembly for every coil board; it is about $5 per module
when ordered in batches of five or more. Hand-solder only J1/J2/J3/C1. Before any
board, the Stage 0 loose-coil rig uses the same coils with leads soldered on (4 joints). The 4x4
boards are then ordered with the coil it picked; only if two values remain do they
come without coils, and you solder 16 (32 joints on large pads).

US landed cost: JLCPCB collects US duties at checkout (DDP). Its FAQ (Mar 2026) lists
25 % Section 301 + 10 %, so the cost model uses **+35 %** on China-made
electronics. LCSC may instead bill duties on arrival. Re-check the live rate.

## Power and wiring rules

The one place for these; the stage pages link here.

- **Supply:** a 5 V supply through a **5 A inline fuse** into J3 (the owner's 5 V 10 A
  barrel supply, with a barrel-jack screw adapter). Set `supply_amps` to the smaller of
  the supply's and the fuse's rating ("5"); the firmware keeps each pulse's coil
  current under 85 % of it. A 5 V 3 A
  USB-C charger also works (`supply_amps: "3"`, a USB-C breakout with 5.1 k CC
  resistors), more slowly.
- **Polarity:** check the supply with the multimeter before connecting. The boards have
  no reverse-polarity protection; +5V and GND are labelled at J3 on the back.
- **J1 IN, J2 OUT:** the ESP32 goes on J1 IN. J2 OUT goes to the next module. The ESP32
  on J2 would get the board's 5 V outputs on its 3.3 V pins.
- **The ESP32 runs from its own USB cable**, and J1 pin 1 (+5V) stays unconnected while
  USB is in (Espressif: USB power and the 5V pin must not both be used). J2 pin 1 is not
  connected on the board, so +5V never runs between modules through the ribbon cable:
  every module takes its power from its own J3.
- **The Stage 0 driver module (DRV8833):** its VCC pin is the coil supply. Never connect
  it to the ESP32's 3.3 V or 5 V pins.

### Controller pins

The **ESP32-S3** is the recommended controller (decision 24): on its second core the
flip engine runs away from Wi-Fi. The ESP32-C6 works the same way with its own config.
Both are 3.3 V parts; the module's input buffers (74AHCT1G125) accept 3.3 V.

| J1 pin | signal | ESP32-S3 DevKitC-1 (`flipflaps.yaml`) | ESP32-C6 DevKitC-1 (`flipflaps_c6.yaml`) |
|---|---|---|---|
| 1 | +5V: **leave unconnected** while the ESP32 has its USB cable in (Espressif: USB power and the 5V pin must not both be used). To run the ESP32 from the wall later, unplug USB, or put a Schottky diode in this lead | (5V) | (5V) |
| 2, 8 | GND | GND | GND |
| 3 | DATA | GPIO11 | GPIO18 |
| 4 | CLK | GPIO12 | GPIO19 |
| 5 | LATCH | GPIO10 | GPIO20 |
| 6 | POL | GPIO13 | GPIO21 |
| 7 | PULSE (the board's 10 k pull-down holds it low while the ESP32 boots) | GPIO14 | GPIO22 |

On the S3 these pins avoid the strapping pins (0, 3, 45, 46), USB (19, 20) and the
flash/PSRAM pins, and GPIO11/12 are the general-purpose SPI MOSI/CLK pins. Any free
GPIOs work; set them in the `substitutions:` at the top of the board's YAML. Optional
supply monitor: 100 k / 47 k divider from 5 V to an ADC1 pin (S3: GPIO4, C6: GPIO2); the
4x4 config reports the lowest voltage in each second ("Supply minimum (1 s)").

J2 of each module goes to J1 of the next with a 2x4 Dupont/ribbon cable, ≤ 30 cm.
Chain the modules in a serpentine (left to right, then right to left) and list them in
that order in the YAML.

## Regenerating the boards

```bash
# KiCad 7 + Python 3.12 with pcbnew
cd electronics/gen
# both boards (4 layers): place, planes and pours, A*. A second argument to finish_router.py
# sets the rounds, and it can be re-run on its own output to resume.
/usr/bin/python3.12 make_pcb.py --rows 4 --cols 4 --strip 38 --out ../pcb/block_4x4/fliphex_block
/usr/bin/python3.12 fab.py ../pcb/block_4x4/fliphex_block.kicad_pcb
/usr/bin/python3.12 make_pcb.py --rows 16 --cols 16 --out ../pcb/module_16x16/fliphex_module
/usr/bin/python3.12 fab.py ../pcb/module_16x16/fliphex_module.kicad_pcb
python3 schematic.py                                                            # sheets in ../schematics
```

`make_pcb.py` places the parts (pixels on a fixed grid, drivers packed into each
cell's free "left zone", registers next to their drivers, the control cluster a few
cells in from the bottom-left corner), pre-routes and locks the coil matrix, and
pours GND on the outer layers and the GND and +5V planes inside. Then
`finish_router.py` (the project's own A* router) routes the rest; Freerouting needed
~50 min per pass on the 16x16 board and still left most of it unrouted (decision 19).
First every GND and +5V pad gets its own locked via into its plane; then the router
routes the signals on the outer layers: short local hops first, then the longest
connections, rip-up and re-route with a crossing penalty and PathFinder-style history
costs, and a repair pass for clearance errors. Signal tracks are 0.15 mm (the board
minimum). The back-side labels carry via keepouts, so no via hole lands in their text.
The 4x4 board takes ~2 min; the 16x16 took 10 rounds (~4 h on this machine) to reach
zero.

Every number comes from `../params.yaml` (pitch, coil offset, hole cells), so the PCB
stays aligned with the CAD frame.
