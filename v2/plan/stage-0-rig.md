# Stage 0: the loose-coil rig (about $40)

The first pixels, before any board is bought. Nine rotors sit in a printed 3x3 frame
over nine CD54 coils in a printed base. Two of the coils have wires soldered to them
and are driven by a DRV8833 driver module. "Loose-coil" means the coils aren't on a
board yet: they're the same factory-made parts the boards use, and nothing is
hand-wound.

**What it settles:** whether the rotor flips at all, the coil value (1 mH, 470 µH or
330 µH), the coil gap, the magnet size, the axle, the pulse width, and the print
clearances. A coil swaps in a minute here; on a board it would mean desoldering 16
coils or reordering. The rig doesn't test the circuit; Stage 1 does.

Power rules, pins and the controller wiring are in
[electronics/README.md](../electronics/README.md#power-and-wiring-rules). Prices are
snapshots; the totals are in [cost-model.md](cost-model.md).

## 1. Buy

| # | item | qty | where (US-friendly first) | ~$ | why |
|---|---|---:|---|---:|---|
| 1 | **CD54 1 mH** unshielded SMD drum inductor (DMBJ CD54-102M, 5.5 Ω) | 20 | LCSC **C2826674** | 1.60 | the default coil |
| 2 | **CD54 330 µH** (DMBJ CD54-331M) | 20 | LCSC **C2826671** (or zoomdo CD54-331M, C49230820) | 1.60 | ~2 A at 5 V, if the hard flip fails |
| 3 | **CD54 470 µH** (XR XRCD54-471K; LCSC lists the XR family as 5.2 x 4.5 mm, so measure it) | 20 (LCSC minimum) | LCSC **C5289437** | 1.60 | the middle option |
| 4 | **N35 disc magnets 3 x 1 mm**, axially magnetised (poles on the flat faces) | 200 | AliExpress ("3x1mm neodymium", ~$3-5) or Amazon (~$8-11) | 5 | the dot magnets, 2 per dot |
| 5 | N35 disc magnets 2 x 1 mm | 100 | same | 3 | test R10; the simulation says they fix a failed hard flip without a bigger coil |
| 6 | **Brass rod 1.0 mm**, K&S #9861 (5 x 300 mm) | 1 pack | US hobby shops / Amazon | 4 | the axle |
| 7 | 18 AWG solid bare copper wire | 1 small spool | hardware store / Amazon | 6 | a cheaper axle to compare (R9) |
| 8 | **DRV8833 dual H-bridge module** | 2 (sold in 4-5 packs) | Amazon / eBay | 8 | drives 2 coils both ways. On arrival: AISEN and BISEN must read 0 Ω to GND (no current-sense resistors), and note whether EEP is pulled up on the module |
| 9 | **DC barrel jack to screw terminal adapter**, female, matching your supply's plug (usually 5.5 x 2.1 mm) | 2 | Amazon (~$1 each in packs) | 2 | for the 5 V 10 A supply: one for the rig, one for the boards |
| 10 | **Inline fuse holder + 5 A fuses** (blade or 5 x 20 mm) | 1 + 5 | auto parts store / Amazon | 3 | a 10 A supply keeps pushing current into a short; the fuse stops it |
| 11 | 1000 µF 10-16 V electrolytic | 2 | any | 1 | across the driver's supply |
| 12 | resistors 100 k + 47 k | 1 each | any kit | - | the ESP32's supply monitor |
| 13 | thin CA glue (super glue) | 1 | any | 3 | the unwired coils (and optionally the magnets and rotor halves) |
| | Dupont jumpers, **M3 x 6 screws** (3), digital calipers | | probably owned (calipers ~$15) | | the coil's height sets the frame height later (R1) |

LCSC charges ~$8-20 shipping, and US duties may be billed on arrival. The same coils
sell on AliExpress in 50-100 packs (search "CD54 1mH") with duties included. Either
works; the land pattern is the same, and spare coils cover repairs later.

## 2. Print

From `mechanical/export/`. Print settings, and how to put the magnets into the rotor
halves: [mechanical/README.md](../mechanical/README.md#printing-on-the-p2s).

1. `fit_coupon.3mf` (15 min), for tests 0.1-0.3 below.
2. `plate_halves_on_3x3_test.3mf` in your "on" colour (e.g. white) and
   `plate_halves_off_3x3_test.3mf` in your "off" colour (e.g. black). ~20 min each, no
   pauses. Then slide the magnets in and put the halves together.
3. `plate_halves_on_3x3_test_axlelock.3mf` and `plate_halves_off_3x3_test_axlelock.3mf`:
   the same rotors with the other way of holding the halves together (test 0.4).
4. `plate_halves_on_3x3_test_2x1mm.3mf` and `plate_halves_off_3x3_test_2x1mm.3mf`: the
   same rotors for the 2x1 discs (test R10).
5. `frame_test_block_3x3.3mf` (black) and `coil_base_test_block_3x3.3mf`.
6. `shim_1.0mm.stl` ×9 (the design height, gap 0.6 mm), `shim_1.2mm.stl` ×2 (gap 0.4) and
   `shim_0.8mm.stl` ×2 (gap 0.8) for test R8.

If the halves give trouble, `plate_rotors_3x3_test.3mf` is the older one-piece rotor,
with the magnets dropped in at two print pauses.

## 3. Fit tests

| test | how | pass |
|---|---|---|
| 0.1 axle in rotor | the coupon's two upright fins have sideways holes from +0.05 mm (1 notch) to +0.35 mm (7 notches), printed like the real bores. Push a 1 mm rod through each hole in the thick fin | pick the hole where the rod falls through freely → `axle_clear_rotor` |
| 0.2 axle in wall | the same in the thin fin | slides in with light friction → `axle_clear_wall` |
| 0.3 magnet tunnel | slide a 3x1 disc along a half's tunnel to its closed end, and drop one into the coupon's magnet row | slides without forcing, sits flat at the closed end, and can't be lifted out → `magnet_fit` |
| 0.4 halves fit: pins or axle-lock | **pins:** press an OFF half onto an ON half without glue. **Axle-lock:** close the halves straight together (each hub tab drops into the other half's end cap), push a rod through, then try to pull them apart; slide the rod out again. Put 3 of each kind in the frame for 0.6 | **pins:** they go in with light pressure, the colour line is even all round, and the halves don't rock → `pin_fit`. **Axle-lock:** they close without forcing, can't be pulled apart while the rod is in, and come apart once it's out. Keep the one that closes cleanly and spins freely in 0.6 → `rotor_join` |
| 0.5 magnets | a loose disc held marked face down over each half's split face; then, after assembly, the same disc at each rotor's ON face and its OFF face | ON halves pull it, OFF halves push it; every glued rotor has one face that attracts and one that repels, the same way round on all 9. A wrong one: pull the halves apart and turn the disc |
| 0.6 free spin | thread the rotors into the 3x3 frame on a rod, no coils. Flick each one, then push it to the left (away from its stop wall) and flick again | every rotor swings stop to stop and settles at a stop in both positions (the stop boss stays in its groove) |

If 0.1-0.3 change a clearance, send the numbers: the rotors and frame are regenerated
before you assemble the rig. (A tight hole can also be reamed with a 1.1 mm drill in
a pin vise.)

## 4. Assemble

1. **Measure the coils** first (test R1).
2. Solder two 10 cm leads to a 1 mH coil, on the side of each pad so the wire doesn't
   sit under the coil. Use a hot iron, quickly: the pads are on the coil's base. Do the
   same for a second coil (the neighbour).
3. Put a 1.0 mm shim in each pocket of the coil base, then a coil; the collar holds it
   sideways. The wired coils go in the centre pocket and the one to its right. Their
   leads go down through the slots under the pad ends and out the back; tape them to
   the back of the base so the magnet can't lift the coil. Unwired coils go in the
   other 7 pockets (every rotor needs its ferrite), each with a drop of glue under it.
4. Put the frame on the base. Drop the 9 rotors in, white face forward, pushing each
   straight back so the stop boss enters the notch in its end cap. Push a 1.0 mm rod
   through each row from the side and cut it flush.
5. Screw the base to the frame (M3 x 6, 3 places).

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

| test | how (multimeter / ESP32) | pass / record |
|---|---|---|
| R1 coil size and resistance | calipers on 5 coils of each value (height, body, top flange); multimeter Ω on each | 1 mH: 5.5 Ω ±10 %; 470 µH and 330 µH lower. Record R and the **height**: it sets the board frame's height (`coil.body_h`) |
| R2 supply sag | "Supply minimum during last pulse" after a 40 ms pulse; then the same with **Both coils ON / OFF** | ≥ 4.5 V at the driver. If lower, shorten the leads or add capacitance |
| R3 first flip | Centre ON / OFF at 30 ms | the rotor flips both ways and stops flat at its stop |
| R4 free-flip width | "Run sweep" at 40, 30, 24, 20, 16, 12, 8 ms (20 flips each way); count the flips by eye | **w0** = the shortest width with 40/40 flips. Simulation: ~16 ms at 0.8 A |
| R5 **hard flip** | turn all 8 neighbours by hand to the colour the centre will flip to; flip the centre 20x each way at 1.5 x w0 | 40/40. **If it fails, try the 2x1 rotors first (R10), then a 470 µH coil, then 330 µH**, and repeat R4-R5. For 330 µH (~2.1 A, more than one driver channel's 1.5 A), wire both channels to the centre coil (OUT1 + OUT3 to one lead, OUT2 + OUT4 to the other, neighbour unplugged) and turn on **Parallel channels**. Sets `coil.part` (and maybe `pixel.magnet_d`) |
| R6 holding | flip, tilt the block 90° each way, tap the table firmly 10x | no dot moves |
| R7 crosstalk | centre ON, press "Crosstalk test" (200 neighbour pulses); repeat with centre OFF | the centre never moves |
| R8 gap | repeat R4/R5 with the 1.2 mm shims (gap 0.4 mm) and the 0.8 mm shims (gap 0.8 mm) | the largest gap that still passes R5 (more tolerance) → `coil.gap` |
| R9 axle | repeat R4 with brass and with 18 AWG copper | the cheaper one, if it changes w0 by < 20 % → `pixel.axle_d` |
| R10 magnet size | the 2x1 rotors, rerun R4-R7 | keep 2x1 if it passes **both** R5 and R6 (it has a quarter of the holding force); it's the cheapest fix. Then `pixel.magnet_d: 2.0` |
| R11 heating | coil R (power off), **Heat test** (1200 flips at 4 per second, 5 min), R again within 10 s | ΔT = (R_after/R_before − 1) / 0.0039. Pass < 30 K (calculated ~15-20 K). The rig has no hardware pulse limiter: stay with it while it runs |

If every 5 V option fails R5, stop and send the results before buying anything. A
higher supply voltage would help, but the boards are designed for 5 V only, so that
means a redesign.

## 7. Before Stage 1

Send the numbers back: the coil part and its height, the gap, the axle, the magnet
size, the pulse width and which halves you kept (pins or axle-lock). `params.yaml` and the board's coil line are updated, and
the CAD, board files and configs are regenerated. If two coil values were too close to
call, Stage 1 orders the boards without coils.

Next: [Stage 1, the 4x4 board](stage-1-board.md).
