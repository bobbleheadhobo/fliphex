# Orders

**Route (decisions 25-26):** Stage 0 checks the physics on a loose-coil rig for about
$35, before any board is bought. The coils are the same factory-made CD54 parts the
boards use, just not on a board yet; nothing is hand-wound. Once it shows the rotor flips and picks the coil, the
4x4 boards are ordered from JLCPCB with that coil on them (Stages 1-2).

**Power (decision 28):** everything runs from a **5 V 10 A barrel-plug supply**
through a **5 A inline fuse**. A USB-C charger (5 V 3 A) works too, more slowly: set
`supply_amps: "3"` in the config and use a USB-C breakout with 5.1 k CC resistors.

An independent review (2026-11-28) checked both orders; its fixes are in these lists.

Prices are snapshots from 2025-26 listings; re-check them, especially tariffs
(see `cost-model.md`).

## First order (Stage 0): the loose-coil rig, about $40

Enough to build and test the first pixels in the 3x3 block, and to choose the coil,
magnet and axle before any board is ordered. Coils press into a printed base and swap
in a minute; an optional 9 V test is possible. It does not test the circuit; the boards
do that.

### Buy

| # | item | qty | where (US-friendly first) | ~$ | why |
|---|---|---:|---|---:|---|
| 1 | **CD54 1 mH** unshielded SMD drum inductor (DMBJ CD54-102M, 5.5 Ω) | 20 | LCSC **C2826674** (~$0.08 each at 5+, ~$0.04 at 3,000+; stock was low at one check) | 1.60 | default coil |
| 2 | **CD54 330 µH** (DMBJ CD54-331M) | 20 | LCSC **C2826671** (or zoomdo CD54-331M, C49230820) | 1.60 | ~2 A at 5 V, if the hard flip fails |
| 3 | **CD54 470 µH** (XR XRCD54-471K; LCSC lists the XR family as 5.2 x 4.5 mm, so measure it; DMBJ's CD54-471M has no LCSC listing) | 20 (LCSC minimum) | LCSC **C5289437** | 1.60 | middle option |
| 4 | **N35 disc magnets 3 x 1 mm**, axially magnetised (poles on the flat faces) | 200 | AliExpress ("3x1mm neodymium", ~$3-5) or Amazon (~$8-11) | 5 | the dot magnets (2 per dot) |
| 5 | N35 disc magnets 2 x 1 mm | 100 | same | 3 | smaller-magnet test (roadmap R10); the sim says they fix a failed hard flip without a bigger coil |
| 6 | **Brass rod 1.0 mm**, K&S #9861 (5 x 300 mm) | 1 pack | US hobby shops / Amazon | 4 | prototype axle |
| 7 | 18 AWG solid bare copper wire | 1 small spool | hardware store / Amazon | 6 | cheaper axle candidate |
| 8 | **DRV8833 dual H-bridge module** | 2 (sold in 4-5 packs) | Amazon / eBay | 8 | drives 2 coils, both directions, no PCB needed. On arrival: AISEN and BISEN must read 0 Ω to GND (no current-sense resistors), and note whether EEP is pulled up on the module |
| 9 | **DC barrel jack to screw terminal adapter**, female, to match your supply's plug (usually 5.5 x 2.1 mm) | 2 | Amazon (~$1 each in packs) | 2 | connects the 5 V 10 A supply; one for the rig, one for the board |
| 10 | **Inline fuse holder + 5 A fuses** (blade or 5 x 20 mm) | 1 + 5 | auto parts store / Amazon | 3 | a 10 A supply keeps pushing current into a short; the fuse stops it |
| 11 | 1000 µF **16 V** electrolytic | 2 | any | 1 | across the driver's supply; 16 V so the optional 9 V test can't hurt it |
| 12 | resistors 100 k + 47 k | 1 each | any kit | - | ESP32 supply monitor |
| 13 | thin CA glue (super glue) | 1 | any | 3 | a drop under each magnet, to join the rotor halves, and to fix the 7 unwired coils |
| 14 | USB-C PD trigger, **fixed 9 V** (jumper or solder-pad set, not the button-programmable ZY12PDN, which can jump to 12-20 V), plus a USB-C PD charger | 1 | eBay/Amazon (~$3-6) | 4 | optional (test R12): only if every 5 V option fails the hard flip. Measure it unloaded before connecting |
| | Dupont jumpers, **M3 x 6 screws** (3) | | probably owned | | M3 x 8 bottom out in the 3.5 mm boss holes |

**LCSC note:** items 1-3 cost under $3, but LCSC charges shipping (~$8-20) and US duties
may be billed on arrival. The same coils sell on AliExpress in 50-100 packs (search
"CD54 1mH") with duties included at checkout. Either works; the land pattern is the
same. The rig's spare coils are not wasted: the second order's boards come with their
coils placed, and the spares cover repairs. Calipers (~$15) are worth having: the
coil's height sets the printed frame's height (roadmap R1).

### Print

From `mechanical/export/`, settings in `mechanical/README.md`:

1. `fit_coupon.3mf` (15 min). Run the fit tests (the upright fins' sideways holes print
   like the real axle holes) and send the results, or update `params.yaml`.
2. The rotors, in two halves (decision 30): `plate_halves_on_3x3_test.3mf` in the colour
   you want for "on" (e.g. white) and `plate_halves_off_3x3_test.3mf` in the "off" colour
   (e.g. black). No pauses; ~20 min each on the P2S. Then put the magnets in and glue
   the halves together (`mechanical/README.md`, "Magnets into the halves").
3. `plate_halves_on_3x3_test_2x1mm.3mf` and `_off_`: the same with pockets for the 2x1
   discs (for test R10). The one-piece `plate_rotors_3x3_test*.3mf` with print pauses is
   still there as a fallback.
4. `frame_test_block_3x3.3mf` (black) and `coil_base_test_block_3x3.3mf` (collars hold
   each coil sideways; slots under the pad ends take the soldered leads out the back).
5. `shim_*.stl`, a few of each: 1.0 mm is the design height (gap 0.6 mm); 1.2 mm gives
   gap 0.4, 0.8 mm gives gap 0.8.

### Wire

```
                 5 A fuse
5 V supply (+) ───[===]───┬──────────────────── DRV8833 VCC (the coil supply, 2.7-10.8 V)
                          │ +
                       1000 µF 16 V      short leads, right at the module
                          │ − (stripe)
5 V supply (−) ───────────┴──────────────────── DRV8833 GND ──── ESP32 GND

DRV8833 VCC ── 100 k ──┬── 47 k ── GND
                       └──── ESP32 ADC pin (supply monitor: S3 GPIO4, C6 GPIO2)

ESP32-S3 GPIO5 → IN1 (AIN1)    GPIO6 → IN2 (AIN2)    OUT1 / OUT2 → centre coil
ESP32-S3 GPIO7 → IN3 (BIN1)    GPIO15 → IN4 (BIN2)   OUT3 / OUT4 → neighbour coil
  (ESP32-C6 instead: GPIO18, 19, 20, 21, and rig_pixel_c6.yaml)
DRV8833 EEP (nSLEEP, "enable"): to the ESP32's 3V3 pin, unless the module pulls it up
ESP32: powered from its own USB cable only (never from the 5 V supply while USB is in)
```

- **VCC on these modules is the coil supply.** Never connect it to the ESP32's 3.3 V
  or 5 V pins.
- Check the barrel supply's polarity with the multimeter before wiring (centre is
  usually +).
- **330 µH coil (test R5):** it draws ~2.1 A, at the edge of one DRV8833 channel. Wire
  both channels to the centre coil (OUT1 + OUT3 to one lead, OUT2 + OUT4 to the other;
  unplug the neighbour) and turn on **Parallel channels** in the firmware.

Flash `firmware/esphome/rig_pixel.yaml` (ESP32-S3; `rig_pixel_c6.yaml` for a C6) and follow Stage 0 in `roadmap.md`.


## Second order (Stages 1-2): the 4x4 boards, about $60-75

Order these once Stage 0 has picked the coil and the gap. Send the results, and the
generated board files and prints are updated with them before you order.

### JLCPCB (~$55-70 delivered)

Files in `electronics/pcb/block_4x4/fab/`:

0. **Check stock first:** search JLCPCB's parts library for the coil (C2826674 for
   1 mH; one check showed only 34 in stock, and 2 boards need 32 plus spares) and
   the 74HC132PW (C8135). If either is short, pre-order it in JLC's parts manager, or
   ask for the board files to be regenerated with a second-source part.
1. Upload `fliphex_block_gerbers.zip`: **4 layers** (decision 27: GND and +5V planes
   inside), 1.6 mm, JLC's default stackup, **5 boards**, any colour, "tented" vias.
2. Turn on **PCB Assembly**: economic, top side, **assemble 2 boards** (3 if you go
   without coils and compare values).
3. Upload `fliphex_block_bom_jlc.csv` and `fliphex_block_cpl_jlc.csv`. They place the
   **coil Stage 0 picked** (regenerated with it; by default the 1 mH CD54-102M).
   If Stage 0 left two coil values close, use **`fliphex_block_bom_jlc_no_coils.csv`**
   and **`fliphex_block_cpl_jlc_no_coils.csv`** instead: the 16 coil positions
   (L0000-L0303) stay empty and you solder the values to compare (2 joints each).
4. In the placement preview, check against the silkscreen:
   - pin 1 of every 74HC595, the 74HC132 and the five-pin buffers (UB1-UB6);
   - the three-pin MOSFETs (Q...);
   - **every diode's cathode band** (D..., K..., DLIM1): a reversed clamp diode shorts
     +5V to GND on the first pulse;
   - all 16 coils turned the same way (a coil turned 180° flips its dot the wrong way).
   If a part is out of stock, pick an in-stock part with the same package and value.
5. Pay with duties included (DDP).

### Hand parts and spares (~$5)

| item | qty | why |
|---|---:|---|
| 1000 µF **10 V** electrolytic, radial **8 mm**, **3.5 mm** pitch (16 V parts are usually 10 mm / 5 mm and don't fit) | 3 | C1 on each board |
| 2x4 pin header, 2.54 mm | 6 | J1/J2 on each board |
| 2-pin screw terminal, 5.08 mm | 3 | J3 (5 V in) on each board |
| 10 k resistor | 1 | PULSE pull-down on the ESP32 side |
| M3 x 5 screws | 9 | board to frame (M3 x 6 and longer bottom out) |
| more 3x1 mm magnets, brass rod | as needed | the rig used 18 magnets; 16 rotors take 32 |

The coils, magnets, rod, barrel adapter, fuse and resistors from the first order carry over.

### Print

From `mechanical/export/`, settings in `mechanical/README.md`:

1. `frame_density_block_4x4.3mf` (black), at the gap Stage 0 picked (regenerated;
   `_gap0.4` and `_gap0.8` variants are there for test 1.8).
2. `plate_halves_on_4x4_block.3mf` and `plate_halves_off_4x4_block.3mf`: 16 rotors' worth
   of halves, then magnets and glue as before. `_2x1mm` versions for the 2x1 discs
   (test 1.10).

### Assemble and wire

- Solder J1, J2 (2x4 headers), J3 (screw terminal) and C1 (1000 µF, mind the polarity)
  on the back of each assembled board.
- Only if you ordered without coils: solder 16 coils onto each board (L0000-L0303; 2
  pads each), one coil value per board, **all turned the same way** (match any
  marking on the coils; a reversed coil flips its dot the wrong way).
- The back is labelled: **J1 IN** (from the ESP32), **J2 OUT** (to a next module), every
  header pin's signal, and +5V / GND at J3.
- Wire the ESP32-S3 to J1 as in `electronics/README.md` (DATA 11, CLK 12, LATCH 10,
  POL 13, PULSE 14, GND, plus 10 k from PULSE to GND on the ESP side). **Leave J1 pin 1
  (+5V) unconnected:** the ESP32 runs from its own USB cable. 5 V supply → 5 A fuse → J3
  (check polarity first; the board has no reverse-polarity protection).
- Optional supply monitor: 5 V -- 100 k --+-- 47 k -- GND, midpoint to GPIO4.
- Flash `firmware/esphome/fliphex_block4x4.yaml` (set `coil_ohms`; `supply_amps` is "10"
  for the barrel supply) and follow Stages 1-2 in `roadmap.md`.
