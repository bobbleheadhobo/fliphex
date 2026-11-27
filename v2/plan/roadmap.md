# Roadmap and test plan

Four stages. Each one looks like the final design and **feeds numbers back into
`params.yaml`** before the next one is ordered or printed.

| stage | what you build | money | time | decides |
|---|---|---|---|---|
| **0. Fit prints** | fit coupon, 9 test rotors, 3x3 frame, coil base | filament | 1 evening | bore/fit clearances, print profile |
| **1. First pixel** | 3x3 test block on the printed coil base, 2 coils wired to a DRV8833 | **~$35** ([first order](first-order.md)) | 1-2 weekends | coil value, gap, magnet size, axle, pulse width |
| **2. Density block** | 4x4 factory-assembled PCB + 4x4 frame: the real electronics | ~$25 + shipping | 1 weekend | matrix drive, crosstalk in an array, firmware |
| **3. First module** | one 16x16 4-layer board (factory SMT) + 2 rotor plates + frame | ~$105 (single-module order) | ~2 weekends incl. 18 h printing | everything at scale; a working panel on a USB-C charger |
| **4. Wall** | 14 more modules in batches of 5, joiners, hangers, 5 V 10 A supply | ~$63-69 per module | months, at your pace | - |

Tools: the multimeter and the ESP32 are enough. **Truly needed:** a USB-C breakout
(5 V, $1) to power things from a phone charger. **Recommended:** digital calipers
(~$15) to measure the coil and print tolerances. **Optional:** a $10 USB logic
analyser if a chain of modules ever misbehaves. The ESP32 measures supply sag
itself, and coil heating is read as resistance change.

---

## Stage 0: fit prints (no electronics)

Print `fit_coupon`, then `plate_rotors_3x3_test` (with both magnet pauses), then
`frame_test_block_3x3` and `coil_base_test_block_3x3` (see `../mechanical/README.md`).

| test | how | pass |
|---|---|---|
| 0.1 axle in rotor | 1 mm rod through each coupon hole | pick the hole where the rod falls through freely: `axle_clear_rotor` |
| 0.2 axle in wall | same, wall row | slides in with light friction: `axle_clear_wall` |
| 0.3 magnet pocket | drop a 3x1 disc in each pocket | sits flat and doesn't fall out upside down: `magnet_fit` |
| 0.4 colour split | look at the 9 rotors | the split runs along the side edge, no black on the white face |
| 0.5 magnets | hold a loose disc near each rotor's white face | all 9 attract (or all repel) the same face: polarity is consistent |
| 0.6 free spin | thread rotors into the 3x3 frame on a rod, no coils | every rotor swings stop to stop with a flick and settles at a stop |

## Stage 1: first pixel (3x3 block, hand-wired)

Setup: solder two 10 cm leads to a CD54 (2 joints) and press it into the centre
pocket of the coil base. Put one more coil in the pocket to the right (the neighbour)
and plain unwired coils in the other 7. Add a 1.0 mm shim under each coil (the design
height), then screw the frame on. Wire ESP32-S3 → DRV8833 → coils (pins in `first-order.md`), and power the
DRV8833 VM from the USB-C breakout with a 1000 µF capacitor across it. Flash
`firmware/esphome/stage1_pixel.yaml`.

| test | how (multimeter / ESP32) | pass / record |
|---|---|---|
| 1.1 coil resistance | multimeter Ω across each coil's leads | 1 mH: 5.5 Ω ±10 %; 470 µH and 330 µH lower. Record R. Expected current = (V − 0.3) / R |
| 1.2 supply sag | "Supply minimum during last pulse" after a 40 ms pulse | ≥ 4.5 V at the DRV8833. If lower, add capacitance or shorten the leads |
| 1.3 first flip | press Centre ON / OFF at 30 ms | the rotor flips both ways and stops flat at its stop |
| 1.4 free-flip width | "Run sweep" at 40, 30, 24, 20, 16, 12, 8 ms (20 flips each way) | record **w0** = shortest width with 40/40 flips. Sim: ~16 ms at 0.8 A |
| 1.5 **hard flip** | turn all 8 neighbours by hand to the colour the centre will flip to; flip the centre 20x each way at 1.5 x w0 | 40/40. **If it fails, try the 2x1 rotors first (1.10), then swap the coil to 470 µH, then 330 µH**, and repeat 1.4-1.5. This sets `coil.part` (and maybe `pixel.magnet_d`). |
| 1.6 holding | flip, tilt the block 90° each way, tap the table firmly 10x | no dot moves |
| 1.7 crosstalk | centre ON, press "Crosstalk test" (200 neighbour pulses); repeat with centre OFF | centre never moves |
| 1.8 gap | repeat 1.4/1.5 with 0.8 and 1.2 mm shims (gap 0.4 / 0.8 mm) | pick the largest gap that still passes 1.5 (more tolerance) → `coil.gap` |
| 1.9 axle | repeat 1.4 with brass, 18 AWG copper, 1.75 mm filament | keep the cheapest that changes w0 by < 20 % → `pixel.axle_d` |
| 1.10 magnet size | print `plate_rotors_3x3_test_2x1mm`, fill with 2x1 discs, rerun 1.4-1.7 | the sim says 2x1 passes 1.5 on the 1 mH coil at 5 V, with a quarter of the holding torque. Keep 2x1 if it passes **both** 1.5 and 1.6; it is the cheapest fix (no bigger supply). Then set `pixel.magnet_d: 2.0` |
| 1.11 heating | coil R before and right after 100 flips at 2 flips/s | ΔT = (R_after/R_before − 1) / 0.0039. Pass < 30 K |

Update `params.yaml` (coil, gap, axle, magnet, pulse) and rebuild the CAD and PCB.

## Stage 2: density block (4x4 PCB)

Order `electronics/pcb/block_4x4/fab/*` from JLCPCB (SMT top side, 5 boards).
Solder J1, J2, J3 and C1. Print `frame_density_block_4x4` and 16 rotors. Flash
`fliphex.yaml` with `module_rows: 4`, `module_cols: 4`, `max_parallel: 4`.

| test | how | pass |
|---|---|---|
| 2.1 idle current | multimeter (A) in series with 5 V, nothing flipping | < 20 mA |
| 2.2 shorts | multimeter Ω between +5V and GND before first power-up | > 1 kΩ |
| 2.3 every dot, both ways | scene `all_on`, then `all_off`, then `checker` | every dot follows, none twitches when not addressed |
| 2.4 pulse limiter | press **Limiter test (PULSE high 5 s)**; read the multimeter (A, in the 5 V lead) during those 5 s | idle current within ~1 s; the 70 ms RC limiter cut the coil although PULSE stayed high |
| 2.5 array crosstalk | scene `life` for 1 h, then **Resync all dots** | resync flips nothing visible (no dot was wrong) |
| 2.6 hard case in an array | all ON, then turn one corner, one edge and one centre dot OFF and ON 20x | 60/60 each |
| 2.7 parallel pulses | Coils per pulse 1 → 4 while `all_on`/`all_off` alternate | no misses at 4; supply min (ADC) ≥ 4.5 V |
| 2.8 calibration | `README` calibration steps 1-4 | widths saved, survive a reboot |

## Stage 3: first module (16x16)

Order `electronics/pcb/module_16x16/fab/*` (1-5 boards) as a **4-layer** board (JLCPCB's
default stackup, 1.6 mm, SMT top side). Print the frame and two
128-rotor plates, then assemble (`assembly-guide.md`).

| test | pass |
|---|---|
| 3.1 tests 2.1-2.3 on 256 dots | as above |
| 3.2 scenes: clock, text, life, waves, image (HA `show_bitmap`) | correct and in the right orientation (row 0 at the top) |
| 3.3 24 h `life` burn-in, then Resync | < 1 wrong dot per 10,000 flips (count from the HA flips sensor) |
| 3.4 HA automation (e.g. a sensor value in the `lambda` scene) | updates within one update_interval |
| 3.5 USB-C power, `max_parallel: 3` | no brown-out resets for a day (ESP32 uptime sensor) |

## Stage 4: wall

| test | pass |
|---|---|
| 4.1 chain order | press **Identify modules**: each module shows its outline and chain index (0 next to the ESP32) | indices run in your serpentine order; every outline sits on its own module |
| 4.2 seams | gap at each seam matches the grid by eye; step between faces < 0.5 mm (feeler: a printed 0.5 mm shim) |
| 4.3 power at the far end | multimeter on the last module's J3 during `checker` with `max_parallel: 8` | ≥ 4.6 V average |
| 4.4 full-wall burn-in | 48 h scene rotation | as 3.3 |
