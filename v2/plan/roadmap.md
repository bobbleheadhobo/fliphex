# Roadmap and test plan

Five stages. Each one looks like the final design and **feeds numbers back into
`params.yaml`** before the next one is ordered or printed. Stage 0 answers the
physics questions for ~$40; the boards are ordered only after that, with the coil it
picked placed by the factory (decision 26). Everything runs from a 5 V 10 A barrel
supply through a 5 A fuse (decision 28). An independent review (2026-11-28) checked
Stages 0-1; its fixes are folded into the tests below.

| stage | what you build | money | time | decides |
|---|---|---|---|---|
| **0. Fit prints + loose-coil rig** | fit coupon, 3x3 frame, 9 rotors, coil base; 2 loose coils on a DRV8833 driver | **~$40** ([first order](first-order.md)) | 1-2 weekends | clearances, **does it flip**, coil value, gap, magnet size, axle, pulse width |
| **1. First dots** | the 4x4 board, factory-assembled **with the coil Stage 0 picked** | ~$60-75 ([second order](first-order.md#second-order-stages-1-2-the-4x4-boards-about-60-75)) | 1 weekend | the circuit: drivers, diodes, limiter, supply dip; confirms Stage 0's numbers on a board |
| **2. Density block** | the same 4x4 boards | $0 | 1 weekend | matrix drive, crosstalk in an array, firmware |
| **3. First module** | one 16x16 4-layer board (factory SMT) + 4 rotor-half plates + frame | ~$109 (single-module order) | ~2 weekends incl. 22 h printing | everything at scale; a working panel |
| **4. Wall** | 14 more modules in batches of 5, joiners, hangers, 5 V 10 A supply | ~$63-69 per module | months, at your pace | - |

Why the loose-coil rig first: the coil value is the design's biggest unknown (research §4). On
the rig a coil swaps in a minute; on a board it means desoldering 16 coils or
reordering. Stage 0 also shows whether the rotor flips at all before ~$65 of boards
is spent. It does not test the circuit; Stage 1 does.

Tools: the multimeter and the ESP32 are enough. **Truly needed:** the 5 V 10 A supply
you have, a barrel-jack screw adapter and a 5 A inline fuse (a USB-C charger plus a
breakout also works, set `supply_amps: "3"`). **Recommended:** digital calipers
(~$15) to measure the coil and print tolerances. **Optional:** a $10 USB logic
analyser if a chain of modules ever misbehaves. The ESP32 measures supply sag
itself, and coil heating is read as resistance change.

---

## Stage 0: fit prints and the loose-coil rig (before any board)

### Fit prints (no electronics)

Print `fit_coupon`, then `frame_test_block_3x3`, `coil_base_test_block_3x3` and
the rotor halves `plate_halves_on_3x3_test` and `plate_halves_off_3x3_test` (any two
colours; magnets go in afterwards; see `../mechanical/README.md`).

| test | how | pass |
|---|---|---|
| 0.1 axle in rotor | 1 mm rod through each sideways hole of the coupon's thick fin (they print like the rotor bore) | pick the hole where the rod falls through freely: `axle_clear_rotor` |
| 0.2 axle in wall | same, thin fin (prints like the frame walls) | slides in with light friction: `axle_clear_wall` |
| 0.3 magnet tube | drop a 3x1 disc down each half's tube (before gluing) | slides to the bottom and sits flat against the skin: `magnet_fit` |
| 0.4 halves fit | press an OFF half onto an ON half without glue | the pins go in with light pressure, the colour line is even all round, and the halves don't rock (`pin_fit`) |
| 0.5 magnets | before the glue sets: a loose disc held marked face down over each half's split face; after gluing: the same disc at each rotor's ON face, then its OFF face | ON halves pull it, OFF halves push it; on every glued rotor one face attracts and the other repels, the same way round on all 9. A wrong one: pull the halves apart and turn the disc |
| 0.6 free spin | thread rotors into the 3x3 frame on a rod, no coils; flick each one, then push it to the left (away from its stop wall) and flick again | every rotor swings stop to stop and settles at a stop, in both positions (the stop boss must stay in its groove) |

If 0.1-0.3 change a clearance, send it back and the rotor and frame prints are
regenerated before the rig is assembled. (Or ream the holes with a 1.1 mm drill in a
pin vise.)

### The loose-coil rig: setup

"Loose-coil" means the coils are not on a board: the same factory-made CD54 parts sit
in a printed base, and two of them get wires soldered to their pads. Nothing is
hand-wound.


Solder two 10 cm leads to a CD54 (2 joints, on the side of each pad) and put it on a
1.0 mm shim (the design height) in the centre pocket of the coil base, leads down
through the slots under the pads; tape the leads at the back so the magnet can't
lift the coil. Do the same for the neighbour in the pocket to the right. The other 7
pockets get unwired coils on shims, each fixed with a drop of glue. Screw the frame on
(M3 x 6). Wire 5 V supply → 5 A fuse → DRV8833 with 1000 µF across it, ESP32-S3 →
DRV8833 → coils (`first-order.md`), and flash `firmware/esphome/rig_pixel.yaml`
(`rig_pixel_c6.yaml` on a C6). The buttons and tests are on the device's web page and
in Home Assistant.

### The loose-coil rig: tests

Numbered R1-R12 so they don't clash with the board's 1.x tests.

| test | how (multimeter / ESP32) | pass / record |
|---|---|---|
| R1 coil size and resistance | calipers on 5 coils of each value: height, body, top flange; multimeter Ω on each | 1 mH: 5.5 Ω ±10 %; 470 µH and 330 µH lower. Record R (expected current = (V − 0.3) / R) and the **height**: it sets the board frame's height, so it goes into `coil.body_h` before any frame is printed |
| R2 supply sag | "Supply minimum during last pulse" after a 40 ms pulse; then the same with **Both coils ON / OFF** (two coils at once) | ≥ 4.5 V at the DRV8833 (the divider sits at the module). If lower, shorten the leads or add capacitance |
| R3 first flip | press Centre ON / OFF at 30 ms | the rotor flips both ways and stops flat at its stop |
| R4 free-flip width | "Run sweep" at 40, 30, 24, 20, 16, 12, 8 ms (20 flips each way); count the flips by eye ("Sweep pulses sent" only counts pulses) | record **w0** = shortest width with 40/40 flips. Sim: ~16 ms at 0.8 A |
| R5 **hard flip** | turn all 8 neighbours by hand to the colour the centre will flip to; flip the centre 20x each way at 1.5 x w0 | 40/40. **If it fails, try the 2x1 rotors first (R10), then swap the coil to 470 µH, then 330 µH**, and repeat R4-R5. For 330 µH, wire both driver channels to the centre coil and turn on **Parallel channels** (one channel is rated 1.5 A). This sets `coil.part` (and maybe `pixel.magnet_d`) |
| R6 holding | flip, tilt the block 90° each way, tap the table firmly 10x | no dot moves |
| R7 crosstalk | centre ON, press "Crosstalk test" (200 neighbour pulses); repeat with centre OFF | centre never moves |
| R8 gap | repeat R4/R5 with 1.2 mm shims (gap 0.4 mm) and 0.8 mm shims (gap 0.8 mm) | pick the largest gap that still passes R5 (more tolerance) → `coil.gap` |
| R9 axle | repeat R4 with brass and 18 AWG copper (a 1.75 mm filament axle needs rotors and frame reprinted with `axle_d: 1.75`; optional) | keep the cheapest that changes w0 by < 20 % → `pixel.axle_d` |
| R10 magnet size | print `plate_halves_on_3x3_test_2x1mm` and `_off_`, fill with 2x1 discs, rerun R4-R7 | the sim says 2x1 passes R5 on the 1 mH coil at 5 V, with a quarter of the holding torque. Keep 2x1 if it passes **both** R5 and R6; it is the cheapest fix (no bigger supply). Then set `pixel.magnet_d: 2.0` |
| R11 heating | coil R (power off), then **Heat test** (1200 flips at 4 per second, 5 min), then R again within 10 s | ΔT = (R_after/R_before − 1) / 0.0039; calc ~15-20 K for 1 mH (+0.3-0.4 Ω, readable on the 200 Ω range). Pass < 30 K. The rig has no hardware pulse limiter: stay with it while it runs |
| R12 9 V (optional) | a **fixed** 9 V PD trigger (measured unloaded first) on the DRV8833 supply, 16 V capacitor, EEP to the ESP32's 3.3 V; repeat R4/R5 with the 1 mH coil | only if R5 failed on every 5 V option: shows whether a 9 V wall supply would fix it |

### Before the second order

Send the numbers back: `params.yaml` (coil part and **height**, gap, axle, magnet, pulse
width) and the coil line of the board BOM are updated, and the CAD, board files and configs are
regenerated. Then order the 4x4 boards (`first-order.md`, second order) with that
coil placed. If two coil values were too close to call, order the boards without
coils (the `_no_coils` BOM/CPL) and solder one value per board.

## Stage 1: first dots (4x4 board)

Setup (`first-order.md`, second order): an assembled board with the coil Stage 0
picked, J1/J2/J3/C1 soldered, the 4x4 frame at the chosen gap (screwed on with M3 x 5),
16 rotors on the chosen axle. ESP32-S3 on J1 with **J1 pin 1 (+5V) left unconnected**
(the ESP32 runs from its own USB cable); 5 V supply → 5 A fuse → J3. Flash
`firmware/esphome/fliphex_block4x4.yaml` with `coil_ohms` set to R1's value. Every
test runs from Home Assistant (**Developer tools → Actions**: `test_pixel`,
`set_pixel`) or the device's web page.

The board adds what the rig skipped: MOSFETs, diodes, the shift-register chain, the
pulse limiter, several coils per pulse and a shared supply. The DRV8833 gives a coil a
little more current than the board (~0.85 A vs ~0.75 A for 1 mH, after the Schottky
diode), so expect w0 up to ~15 % longer; a bigger gap points at the circuit, not the
coil.

| test | how (multimeter / ESP32) | pass / record |
|---|---|---|
| 1.1 coil check | power off, multimeter Ω across the pads of one coil per row | within 10 % of R1 (the right part was placed) |
| 1.2 power-up | before power: Ω between +5V and GND on J3; then multimeter (A) in series with 5 V, nothing flipping | > 1 kΩ; then < 20 mA idle |
| 1.3 first flip | `test_pixel` on dot (1,1), ON then OFF, 30 ms | it flips both ways and stops flat at its stop |
| 1.4 free-flip width | `test_pixel` on 4 dots at 40, 30, 24, 20, 16, 12, 8 ms, 10 flips each way | **w0** within ~20 % of R4. Longer: the drivers and diodes drop more than expected (check 1.7) |
| 1.5 **hard flip** | `set_pixel` the 8 neighbours of (1,1) to the colour it will flip to (they stay set: `set_pixel` switches to the "manual" scene); flip (1,1) 20x each way with `test_pixel` at 1.5 x w0; repeat for (2,2) | 40/40 each. If R5 passed but this fails: check 1.7, then the 2x1 rotors |
| 1.6 holding | tilt the board 90° each way, tap the table firmly 10x | no dot moves |
| 1.7 supply dip | "Supply minimum (1 s)" while scenes `all_on` and `all_off` alternate with Coils per pulse = 4 | ≥ 4.5 V at the board. If lower, shorter or thicker supply leads |
| 1.8 gap (only if R8 left it open) | print `frame_density_block_4x4_gap0.4` and `_gap0.8`, move the rotors over, repeat 1.4/1.5 | pick the largest gap that still passes 1.5 → `coil.gap` |
| 1.9 axle (only if R9 left it open) | one row each on brass, 18 AWG copper, 1.75 mm filament | keep the cheapest that changes w0 by < 20 % → `pixel.axle_d` |
| 1.10 magnet size (only if R10 left it open) | two rows of rotors from `plate_halves_on_4x4_block_2x1mm` / `_off_` | compare holding (1.6) and the hard flip (1.5) |
| 1.11 heating | coil R across its pads (power off), 5 min of scene `life`, power off and R again within 10 s | ΔT = (R_after/R_before − 1) / 0.0039. Pass < 30 K |

Send back anything that changed; the 16x16 module files are regenerated before
Stage 3.

## Stage 2: density block (the same 4x4 boards)

No new order: the Stage 1 boards, the frame at the chosen gap and rotors with the
chosen magnets. Keep `fliphex_block4x4.yaml` (`coil_ohms` set to the measured value).

| test | how | pass |
|---|---|---|
| 2.1 every dot, both ways | scene `all_on`, then `all_off`, then `checker` | every dot follows, none twitches when not addressed |
| 2.2 pulse limiter | press **Limiter test (PULSE high 2 s)**; read the multimeter (A, in the 5 V lead) during those 2 s | idle current within ~1 s; the 70 ms RC limiter cut the coil although PULSE stayed high |
| 2.3 array crosstalk | scene `life` for 1 h, then **Resync all dots** | resync flips nothing visible (no dot was wrong) |
| 2.4 hard case in an array | all ON, then turn one corner, one edge and one centre dot OFF and ON 20x | 60/60 each |
| 2.5 parallel pulses | Coils per pulse 1 → 4 while `all_on`/`all_off` alternate | no misses at 4; supply min (ADC) ≥ 4.5 V |
| 2.6 calibration | `README` calibration steps 1-4 | widths saved, survive a reboot |

## Stage 3: first module (16x16)

Order `electronics/pcb/module_16x16/fab/*` (1-5 boards) as a **4-layer** board (JLCPCB's
default stackup, 1.6 mm, SMT top side). Print the frame and four 128-half plates (two ON,
two OFF), put the magnets in and glue the halves, then assemble (`assembly-guide.md`).

| test | pass |
|---|---|
| 3.1 tests 2.1-2.3 on 256 dots | as above |
| 3.2 scenes: clock, text, life, waves, image (HA `show_bitmap`) | correct and in the right orientation (row 0 at the top) |
| 3.3 24 h `life` burn-in, then Resync | < 1 wrong dot per 10,000 flips (count from the HA flips sensor) |
| 3.4 HA automation (e.g. a sensor value in the `lambda` scene) | updates within one update_interval |
| 3.5 power: 5 V 10 A supply through the fuse, `supply_amps: "10"` (or a USB-C charger with `"3"`) | no brown-out resets for a day (ESP32 uptime sensor) |

## Stage 4: wall

| test | pass |
|---|---|
| 4.1 chain order | press **Identify modules**: each module shows its outline and chain index (0 next to the ESP32) | indices run in your serpentine order; every outline sits on its own module |
| 4.2 seams | gap at each seam matches the grid by eye; step between faces < 0.5 mm (feeler: a printed 0.5 mm shim) |
| 4.3 power at the far end | multimeter on the last module's J3 during `checker` with `max_parallel: 8` | ≥ 4.6 V average |
| 4.4 full-wall burn-in | 48 h scene rotation | as 3.3 |
