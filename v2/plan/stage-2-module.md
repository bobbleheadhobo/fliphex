# Stage 2: the first 16x16 module (about $190, with a spare board)

> **Written for the octagon rotor.** The pixel is now a hinged flap ([decision 42](../docs/decision-log.md));
> this page will be updated with [Stage 0](stage-0-rig.md)'s results before anything here is ordered.

One full module: 256 dots on a 240 mm board, a printed frame and 256 rotors. It's the
building block of the wall and works on its own.

## 1. Order

- **Board:** `electronics/pcb/module_16x16/fab/` at JLCPCB, the same way as the 4x4
  board in Stage 1: **4 layers**, 1.6 mm, default stackup, **5 boards, 2 assembled**
  (JLCPCB's minimum; the second assembled board becomes the wall's second module),
  economic assembly, top side, with `fliphex_module_bom_jlc.csv` and
  `fliphex_module_cpl_jlc.csv`. Check
  coil stock first and run the same placement-preview checks. The 4-layer price is the
  least certain number in the cost model: get the quote before ordering.
- **Hand parts:** two 2x4 headers, one 2-pin 5.08 mm screw terminal, one 1000 µF 10 V
  (8 mm, 3.5 mm pitch), 9 M3 x 5 screws, 16 axle rods of 240 mm, 512 magnets of the size
  Stage 0 picked (N35 or N38, not stronger).

## 2. Print

From `mechanical/export/` (about 18 h on the P2S in total):

- `frame_module_16x16.3mf` (black, ~4 h).
- `plate_halves_on_16x8_half_module.3mf` ×2 in the "on" colour and
  `plate_halves_off_16x8_half_module.3mf` ×2 in the "off" colour (~3.5 h each). Then the
  magnets and halves ([mechanical/README.md](../mechanical/README.md#printing-on-the-p2s)).

## 3. Assemble

1. **Inspect the board.** Coils straight and flat, diode stripes all the same way within
   a row, no solder bridges on the TSSOPs. Multimeter: **+5V to GND > 1 kΩ**.
2. **Back parts:** J1 (IN) and J2 (OUT) headers, J3 screw terminal and C1 (the stripe is
   minus, to GND).
3. **Power up without rotors:** 5 V → 5 A fuse → J3 through the multimeter on its 10 A
   range: idle current < 20 mA. Connect the ESP32 to J1 IN (pin 1 unconnected while it
   is on USB), flash `firmware/esphome/flipflaps.yaml` with one module, and check the log:
   "Size: 16x16". Scene `checker`: a loose disc magnet held over a coil jumps when it
   fires (every coil fires every 3 s).
4. **Frame:** place it on the front so the 9 bosses sit on the 9 board holes.
5. **Rotors, row by row from the top:** 16 rotors per row, white face forward, stop
   groove on the right. Thread a straightened 240 mm rod from the left through every
   wall and rotor; if it stops at a rotor, lift that rotor's far end a little. Flick
   each rotor: it must swing stop to stop. Cut the rod ends flush and file off the
   burr. Don't bend them: a bent end holds the next module ~1 mm away at the seam.
6. **Screws:** turn the module face down on a towel and drive M3 x 5 through the board
   holes into the bosses (M3 x 8 where a joiner or hanger plate goes on top later). Don't
   over-tighten (plastic thread).
7. **First light:** scene `all_on`, then `all_off`, then `checker`. Note any dot that
   doesn't follow. Usual causes: a rotor rubs a wall (re-seat it, check the rod), a
   flipped magnet (the dot can't be steered: fix that rotor; test 0.5 catches it), or a
   weak flip (calibration).
8. **Calibrate** (firmware README, steps 1-5) and save.

## 4. Tests

| test | pass |
|---|---|
| 2.1 tests 1.9-1.11 on all 256 dots | as in Stage 1 |
| 2.2 scenes: clock, text, life, waves, image (HA `show_bitmap`) | correct, and the right way up (row 0 at the top) |
| 2.3 24 h of `life`, then **Resync all dots** | < 1 wrong dot per 10,000 flips (the HA **Flips total** sensor counts them) |
| 2.4 an HA automation (e.g. a sensor value in the `lambda` scene) | updates within one update interval |
| 2.5 a day on the 5 V supply through the fuse (`supply_amps: "5"`) | no brown-out resets (the **Uptime** sensor never drops back) |
| 2.6 hard flip far from the drivers | the buses are 225 mm long, so the dots farthest from their drivers get the least current. Scene `all_on`, then `sweep_pixel` count 20 at your Pulse width on dots (15,7) and (7,0); scene `all_off` and the same | 20/20 hard flips each way on both. If not, see 1.5, or lower Coils per pulse |

Next: [Stage 3, the wall](stage-3-wall.md).
