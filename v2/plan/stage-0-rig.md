# Stage 0: the loose-coil rig (about $40)

> **On hold ([decision 40](../docs/decision-log.md)):** the pixel is being re-chosen with the
> [prototypes](../prototypes/README.md). Don't buy or print for Stage 0 yet; this page will be updated
> for the design that wins.

The first pixels, before any board is bought. Nine rotors sit in a printed 3x3 frame
over nine CD54 coils in a printed base. Two of the coils have wires soldered to them
and are driven by a DRV8833 driver module. "Loose-coil" means the coils aren't on a
board yet: they're the same factory-made parts the boards use, and nothing is
hand-wound.

**What it settles:** whether the rotor flips at all, the coil value (1 mH or 470 µH),
the coil gap, the magnet size, the axle, the pulse width, the print clearances and
which rotor halves you keep. A coil swaps in a minute here; on a board it would mean
desoldering 16 coils or reordering. The rig doesn't test the circuit; Stage 1 does.

Power rules, pins and the controller wiring are in
[electronics/README.md](../electronics/README.md#power-and-wiring-rules). Prices are
snapshots; the totals are in [cost-model.md](cost-model.md).

## 1. Buy

| # | item | qty | where (US-friendly first) | ~$ | why |
|---|---|---:|---|---:|---|
| 1 | **CD54 1 mH** unshielded SMD drum inductor (DMBJ CD54-102M, 5.5 Ω) | 20 | LCSC **C2826674** | 1.60 | the default coil |
| 2 | **CD54 470 µH** (XR XRCD54-471K; LCSC lists the XR family as 5.2 x 4.5 mm, so measure it) | 20 (LCSC minimum) | LCSC **C5289437** | 1.60 | the fallback if the 2x1 magnets don't fix the hard flip (R5). A 330 µH part gives no more pull than this one (decision 39) |
| 3 | **N35 disc magnets 3 x 1 mm**, axially magnetised (poles on the flat faces). N38 is fine; **not N42-N52**: a stronger magnet makes the hard flip harder | 200 | AliExpress ("3x1mm neodymium", ~$3-5) or Amazon (~$8-11) | 5 | the dot magnets, 2 per dot |
| 4 | N35 disc magnets 2 x 1 mm (same grade rule) | 100 | same | 3 | test R10: the likely fix for a failed hard flip, without a different coil |
| 5 | **Brass rod 1.0 mm**, K&S #9861 (5 x 300 mm) | 1 pack | US hobby shops / Amazon | 4 | the axle |
| 6 | 18 AWG solid bare copper wire | 1 small spool | hardware store / Amazon | 6 | a cheaper axle to compare (R9) |
| 7 | **DRV8833 dual H-bridge module** | 2 (sold in 4-5 packs) | Amazon / eBay | 8 | drives 2 coils both ways. On arrival: AISEN and BISEN must read 0 Ω to GND (no current-sense resistors), and note whether EEP is pulled up on the module |
| 8 | **DC barrel jack to screw terminal adapter**, female, matching your supply's plug (usually 5.5 x 2.1 mm) | 2 | Amazon (~$1 each in packs) | 2 | for the 5 V 10 A supply: one for the rig, one for the boards |
| 9 | **Inline fuse holder + 5 A fuses** (blade or 5 x 20 mm) | 1 + 5 | auto parts store / Amazon | 3 | a 10 A supply keeps pushing current into a short; the fuse stops it |
| 10 | 1000 µF **10 V** electrolytic, radial **8 mm, 3.5 mm pitch** (the part Stage 1's boards take) | 2 | any | 1 | across the driver's supply |
| 11 | resistors: 100 k + 47 k, and **1.2 Ω + 0.5 Ω, ½ W** | 1 each | any kit / Amazon | 1 | the ESP32's supply monitor; the hard flip at the board's lowest supply (R5) |
| 12 | thin CA glue (super glue) | 1 | any | 3 | the unwired coils (and optionally the magnets and rotor halves) |
| | **M3 x 6 screws** (3); hookup wire: your 21 AWG copper wire (scrape the enamel off the ends if it's magnet wire) or Dupont jumpers; digital calipers (recommended, ~$15) | | probably owned | | the coil's height sets the shims and the frame height (R1) |

LCSC charges ~$8-20 shipping, and US duties may be billed on arrival. The same coils
sell on AliExpress in 50-100 packs (search "CD54 1mH") with duties included. Either
works; the land pattern is the same, and spare coils cover repairs later.

## 2. Print

From `mechanical/export/`. Print settings, and how to put the magnets into the rotor
halves: [mechanical/README.md](../mechanical/README.md#printing-on-the-p2s).

1. `fit_coupon.3mf` (~25 min, at the rotor settings), for tests 0.1-0.4, 0.7 and 0.8.
   Do these first: if a clearance is off, the rotors and frame are regenerated before
   you print them.
2. `plate_halves_on_3x3_test.3mf` in your "on" colour (e.g. white) and
   `plate_halves_off_3x3_test.3mf` in your "off" colour (e.g. black). ~20 min each, no
   pauses. Then slide the magnets in and put the halves together.
3. `plate_halves_on_3x3_test_axlelock.3mf` and `plate_halves_off_3x3_test_axlelock.3mf`:
   the same rotors with the other way of holding the halves together (test 0.4).
4. `plate_halves_on_3x3_test_2x1mm.3mf` and `plate_halves_off_3x3_test_2x1mm.3mf`: the
   same rotors for the 2x1 discs (test R10).
5. `frame_test_block_3x3.3mf` (black) and `coil_base_test_block_3x3.3mf`.
6. `shim_0.8mm.stl`, `shim_1.0mm.stl` and `shim_1.2mm.stl`, 9 of each (a few minutes).
   After R1 you use the size that puts your coils at the design height, and the others
   for R8.

If the halves give trouble, `plate_rotors_3x3_test.3mf` is the older one-piece rotor,
with the magnets dropped in at two print pauses.

## 3. Fit tests

The coupon's notches index each size: 1 notch = the smallest.

| test | how | pass |
|---|---|---|
| 0.1 axle in rotor | the coupon's thick fin has sideways holes from +0.05 to +0.35 mm, printed like the rotor's whole bores (axle-lock, one-piece). Push a 1 mm rod through each. Then put the two split-bore blocks face to face, notches together, and push the rod through each pair (the pins rotor's bore is split like this) | pick the hole where the rod falls through freely → `axle_clear_rotor`; the pair the rod slides through freely → `axle_clear_split` |
| 0.2 axle in wall | the same in the middle fin (0.8 mm, a frame wall) | slides in with light friction → `axle_clear_wall` |
| 0.3 magnet tunnel | slide a 3x1 disc into each of the coupon's three tunnels to the closed end; then into a half's tunnel | it slides without forcing and sits flat at the closed end → `magnet_fit` and `tunnel_clear`. The middle tunnel is the current design |
| 0.4 halves fit: pins or axle-lock | push the coupon's pin into each of its three sockets. Then **pins:** press an OFF half onto an ON half without glue. **Axle-lock:** close the halves straight together (each hub tab drops into the other half's end cap), push a rod through, then try to pull them apart; slide the rod out again. Put 3 of each kind in the frame for 0.6 | the socket that takes the pin with light pressure → `pin_fit`. **Pins:** they go in with light pressure, the colour line is even all round, and the halves don't rock. **Axle-lock:** they close without forcing, can't be pulled apart while the rod is in, and come apart once it's out. Keep the one that closes cleanly and spins freely in 0.6 → `rotor_join` |
| 0.5 magnets | the **reference disc** (mechanical README) held marked face down over each half's split face; then, after assembly, at each rotor's ON face and its OFF face | ON halves pull it, OFF halves push it; every rotor has one face that attracts and one that repels, the same way round on all 9. A wrong one: open the halves and turn the disc |
| 0.6 free spin | thread the rotors into the 3x3 frame on a straightened rod, no coils. Flick each one, then push it to the left (away from its stop wall) and flick again | every rotor swings freely from stop to stop without catching, and the stop boss stays in its groove. (Without coils there is no detent, so it may come to rest anywhere in between) |
| 0.7 thin walls | look at the coupon's thinnest fin (0.45 mm, a frame's edge wall) and the stop boss on it | the fin is solid along its whole length, its holes are round and the boss is there. If not, set Bambu Studio's **Wall generator to Arachne** for the frames |
| 0.8 screw boss | drive an M3 x 5 into the coupon's round boss | it threads in ~4 mm, firmly, and the boss doesn't crack |

If 0.1-0.4 change a clearance, send the numbers: the rotors and frame are regenerated
before you assemble the rig. (A tight hole can also be reamed with a 1.1 mm drill in
a pin vise.)

## 4. Assemble

1. **Measure the coils** first (test R1). Your shim is **1.0 + (4.5 − h)** mm for coil
   height h, rounded to the nearest printed size (0.6 and 1.4 mm come from `build.py
   --extras`).
2. Solder two 10 cm leads to a 1 mH coil, on the side of each pad so the wire doesn't
   sit under the coil. Use a hot iron, quickly: the pads are on the coil's base. Do the
   same for a second coil (the neighbour).
3. Put a shim in each pocket of the coil base, then a coil; the collar holds it
   sideways. The wired coils go in the centre pocket and the one to its right. Their
   leads go down through the slots under the pad ends and out the back; tape them to
   the back of the base so the magnet can't lift the coil. The other 7 pockets get
   unwired coils (every rotor needs its ferrite), glued for good: a drop on the pocket
   floor, the shim, a drop on the shim, then the coil.
4. Put the frame on the base. Drop in **only the centre rotor** for now, white face
   forward, pushing it straight back so the stop boss enters the notch in its end cap.
   Straighten a 1.0 mm rod by rolling it under a ruler, push it through the middle row
   from the side (if it stops at a rotor, lift that rotor's far end a little) and cut
   it flush. R3, R4, R9 and R11 test this one dot on its own; the 8 neighbours go in
   for R5.
5. Screw the base to the frame: M3 x 6 through the counterbored holes, 3 places.

To swap a coil later: unscrew the base, untape the leads, lift the coil out of its
collar and put the next one in.

## 5. Wire

```
                 5 A fuse
5 V supply (+) ───[===]───┬──────────────────── DRV8833 VCC (the coil supply, 2.7-10.8 V)
                          │ +
                       1000 µF          short leads, right at the module
                          │ − (stripe)
5 V supply (−) ───────────┴──────────────────── DRV8833 GND ──── ESP32 GND

DRV8833 VCC ── 100 k ──┬── 47 k ── GND
                       └──── ESP32 ADC pin (supply monitor: S3 GPIO4, C6 GPIO2)

ESP32-S3 GPIO5 → IN1 (AIN1)    GPIO6 → IN2 (AIN2)    OUT1 / OUT2 → centre coil
ESP32-S3 GPIO7 → IN3 (BIN1)    GPIO15 → IN4 (BIN2)   OUT3 / OUT4 → neighbour coil
  (ESP32-C6 instead: GPIO18, 19, 20, 21, and rig_pixel_c6.yaml)
DRV8833 EEP (nSLEEP, "enable"): to the ESP32's 3V3 pin, unless the module pulls it up
ESP32: powered from its own USB cable only
```

- **VCC on these modules is the coil supply.** Never connect it to the ESP32's 3.3 V or
  5 V pins.
- Check the barrel supply's polarity with the multimeter before wiring (centre is
  usually +).

Flash `firmware/esphome/rig_pixel.yaml` (`rig_pixel_c6.yaml` on a C6). The buttons and
tests are on the device's web page and in Home Assistant.

## 6. Tests

A **hard flip** turns a dot toward the colour all 8 of its neighbours already show
(their magnets hold it back); the other direction is easy. Count flips by eye.

| test | how (multimeter / ESP32) | pass / record |
|---|---|---|
| R1 coils | calipers on 5 coils of each value (height, body, top flange). Multimeter Ω on each: touch the probes together first and subtract that reading | 1 mH: 5.5 Ω ±10 %; 470 µH lower. Record R and the **height of the tallest**: it sets the board frame's height (`coil.body_h`) and your shim |
| R2 supply and current | "Supply minimum during last pulse" after a 40 ms pulse, then the same with **Both coils ON / OFF**. Then the multimeter on its 10 A range in the 5 V lead: **Hold centre 2 s** | ≥ 4.5 V at the driver (if lower: shorter leads or more capacitance). Coil current ~0.84 A (1 mH) or ~1.7 A (470 µH) |
| R3 first flip (centre rotor only) | set **Pulse width** to 30 ms, then Centre ON / OFF | the rotor flips both ways and stops flat at its stop |
| R4 free flip (centre rotor only) | **Flips per sweep step** 10; **Run sweep** at 24 ms, then 2 ms shorter each time until a flip misses | **w_free** = the shortest width with 20/20. Model: ~15 ms at 0.84 A |
| R5 **hard flip** (all 9 rotors) | put the 8 other rotors in. Turn them all white by hand, then Run sweep from 30 ms down in 2 ms steps: the flips to white are the hard ones. Turn them black and do the same for the flips to black. **w_hard** = the longer of the two shortest widths with 10/10 hard flips. Then put the **1.2 Ω** resistor (0.5 Ω for 470 µH) in series with the centre coil, which drops its current to what a board gets at 4.5 V, and run 10 flips each way at 1.25 x w_hard, neighbours white and then black | pass: a w_hard exists, 1.25 x w_hard ≤ 40 ms, and 10/10 hard flips each way with the resistor. **3x1 magnets on 1 mH are expected to fail** (the model needs ~250-270 ampere-turns, 1 mH gives ~225): go to R10, and if the 2x1 magnets fail too, the 470 µH coil. Sets `coil.part`, maybe `pixel.magnet_d`, and the pulse width (1.25 x w_hard) |
| R6 holding (all 9) | flip, tilt the block 90° each way, tap the table firmly 10x | no dot moves |
| R7 crosstalk (all 9) | centre ON, press "Crosstalk test" (200 neighbour pulses); repeat with centre OFF | the centre never moves |
| R8 gap (all 9) | repeat R5 with shims 0.2 mm thinner and 0.2 mm thicker than yours. The real gap is **6.10 − coil height − shim** (mm) | `coil.gap` = **one 0.2 mm step below** the largest gap that passes R5 (a board's coils may sit a little farther away) |
| R9 axle (centre rotor) | repeat R4 with brass and with 18 AWG copper (straightened) | the cheaper one, if it changes w_free by < 20 % → `pixel.axle_d` |
| R10 magnet size (all 9, after R7) | the 2x1 rotors: rerun R5-R7 | keep 2x1 if it passes **both** R5 and R6 (a quarter of the holding force, still far above what tilting and taps need). Model: hard flip at ~21-23 ms, also with the resistor. Then `pixel.magnet_d: 2.0` |
| R11 heating (centre rotor) | coil R (power off), **Heat test** (1200 flips at 2 per second, 10 min; **Stop heat test** ends it), R again within 10 s | ΔT = (R_after/R_before − 1) / 0.0039. Pass < 40 K [calc: ~25-45 K in the rig's plastic pocket; less on a board]. Stop early if the base near the coil softens. The rig has no hardware pulse limiter: stay with it while it runs |

If R5 fails with the 2x1 magnets and with the 470 µH coil, stop and send the results
before buying anything. A higher supply voltage would help, but the boards are
designed for 5 V only, so that means a redesign.

## 7. Before Stage 1

Send the numbers back: the coupon results (0.1-0.4), the coil part and the tallest
coil's height, the real gap, the axle, the magnet size, w_hard and which halves you
kept (pins or axle-lock). `params.yaml` and the board's coil line are updated, and the
CAD, board files and configs are regenerated. If two coil values were too close to
call, Stage 1 orders the boards without coils.

Next: [Stage 1, the 4x4 board](stage-1-board.md).
