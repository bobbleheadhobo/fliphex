# Stage 0: the flap rig (about $40)

The first real-size pixels, before any board is bought. Nine hinged flaps sit on a
printed 3x3 block over nine CD54 coils in a printed base ([decision 42](../docs/decision-log.md)).
Two of the coils have wires soldered to them and are driven by a DRV8833 driver module.
"Loose-coil" means the coils aren't on a board yet: they're the same factory-made parts
the boards use, and nothing is hand-wound.

![the test block, centre flap mid-flip](../mechanical/renders/flap_block_3x3.png)
![a section through one row: the disc beside each hinge, the coil under it](../mechanical/renders/flap_section.png)

**What it settles:**
- whether a real-size flap flips, lands and holds;
- which coil and magnet go together: the **470 µH coil with 3x1 discs** (favoured: the
  best margins in the simulations) or the **1 mH coil with 2x1 discs** (half the
  current, but a weak hold and longer pulses);
- the coil gap, the rod, the pulse width and the print clearances.

A coil swaps in a minute here; on a board it would mean desoldering 16 coils or
reordering. The rig doesn't test the circuit; Stage 1 does.

**Run every test with the rig standing on its edge, hinges upright,** the way a wall
holds it. Lying flat, the flap's own weight pushes on it about as hard as the coil does,
and the results would mislead.

Power rules, pins and the controller wiring are in
[electronics/README.md](../electronics/README.md#power-and-wiring-rules). Prices are
snapshots.

## 1. Buy

| # | item | qty | where (US-friendly first) | ~$ | why |
|---|---|---:|---|---:|---|
| 1 | **CD54 470 µH** (XR XRCD54-471K; LCSC lists the XR family as 5.2 x 4.5 mm, so measure it) | 20 (LCSC minimum) | LCSC **C5289437** | 1.60 | the favoured coil, with the 3x1 discs |
| 2 | **CD54 1 mH** unshielded SMD drum inductor (DMBJ CD54-102M, 5.5 Ω) | 20 | LCSC **C2826674** | 1.60 | the lower-current option, with the 2x1 discs; also the unwired coils under the neighbours |
| 3 | **N35 disc magnets 3 x 1 mm**, axially magnetised (poles on the flat faces). N38 is fine; **not N42-N52**: a stronger magnet is held harder by the coil's iron | 100 | AliExpress ("3x1mm neodymium", ~$3-5) or Amazon (~$8-11) | 5 | one per flap |
| 4 | N35 disc magnets 2 x 1 mm (same grade rule) | 100 | same | 3 | the flaps for the 1 mH coil |
| 5 | **Brass rod 1.0 mm**, K&S #9861 (5 x 300 mm) | 1 pack | US hobby shops / Amazon | 4 | the hinge rods |
| 6 | 18 AWG solid bare copper wire | 1 small spool | hardware store / Amazon | 6 | a cheaper rod to compare (R9) |
| 7 | **DRV8833 dual H-bridge module** | 2 (sold in 4-5 packs) | Amazon / eBay | 8 | drives 2 coils both ways. On arrival: AISEN and BISEN must read 0 Ω to GND (no current-sense resistors), and note whether EEP is pulled up on the module |
| 8 | **DC barrel jack to screw terminal adapter**, female, matching your supply's plug (usually 5.5 x 2.1 mm) | 2 | Amazon (~$1 each in packs) | 2 | for the 5 V 10 A supply: one for the rig, one for the boards |
| 9 | **Inline fuse holder + 5 A fuses** (blade or 5 x 20 mm) | 1 + 5 | auto parts store / Amazon | 3 | a 10 A supply keeps pushing current into a short; the fuse stops it |
| 10 | 1000 µF **10 V** electrolytic, radial **8 mm, 3.5 mm pitch** (the part Stage 1's boards take) | 2 | any | 1 | across the driver's supply |
| 11 | resistors: 100 k + 47 k, and **1.2 Ω + 0.5 Ω, ½ W** | 1 each | any kit / Amazon | 1 | the ESP32's supply monitor; the hard flip at the board's lowest supply (R5) |
| 12 | thin CA glue (super glue) | 1 | any | 3 | the seven unwired coils |
| | **M3 x 8 screws** (4); hookup wire: your 21 AWG copper wire (scrape the enamel off the ends if it's magnet wire) or Dupont jumpers; digital calipers (recommended, ~$15) | | probably owned | | the coil's height sets the shims (R1) |

LCSC charges ~$8-20 shipping, and US duties may be billed on arrival. The same coils
sell on AliExpress in 50-100 packs (search "CD54 470uH", "CD54 1mH") with duties
included. Either works; the land pattern is the same.

## 2. Print

From `mechanical/export/`, with the settings in
[mechanical/README.md](../mechanical/README.md#printing-on-the-p2s):

1. `fit_coupon.3mf` (~25 min, at the rotor-half settings) for tests 0.1-0.3. Do these
   first: if a clearance is off, the flaps and block are regenerated before you print them.
2. `flap_plate_3x1.3mf` and `flap_plate_2x1.3mf`: 12 flaps each (9 + 3 spares), white +
   black on the AMS, **0.15 mm layers**, textured PEI. Each flap prints black face down
   and changes colour once, halfway up.
3. `flap_block_3x3.3mf` (black, with a white top layer on each cell's white half; it
   prints plate-down with the fins up) and `flap_coil_base_3x3.3mf` (any colour), at
   0.20 mm.
4. `flap_shims.3mf`: 9 shims each of 0.6, 1.0 and 1.4 mm, and 4 each of 0.8 and 1.2 mm
   (a few minutes). The notches aren't needed: they're sorted by thickness on the plate.

## 3. Fit tests

The coupon's notches index each size: 1 notch = the smallest.

| test | how | pass |
|---|---|---|
| 0.1 rod in a flap | the coupon's thick fin has sideways holes from +0.05 to +0.35 mm, printed the way a flap's hinge bore prints. Push a 1 mm rod through each | the hole the rod falls through freely → `axle_clear_rotor` (the flap's bore) |
| 0.2 rod in a fin | the same in the middle fin | slides in with light friction → `axle_clear_wall` (the block's fins) |
| 0.3 disc slot | slide a 3x1 disc into each of the coupon's three tunnels to the closed end | slides without forcing and sits flat → `magnet_fit` and `tunnel_clear` (the flap's slot). The middle tunnel is the current design |
| 0.4 discs | make a **reference disc** (mechanical README). Lay each flap white face up and push a disc, **marked face up**, into the slot in its hinge edge with a toothpick, past the hole, until it stops. Then hold the reference disc marked face down over each flap's white face | every flap does the same: all pull it, or all push it. A flap that differs has its disc upside down: push it out with the toothpick and turn it over |
| 0.5 free swing | thread the flaps on their rods (assembly step 4) with no coils, rig on its edge | every flap swings freely from one half to the other and lies flat on both |

If 0.1-0.3 change a clearance, send the numbers: the flaps and block are regenerated
before you assemble the rig. (A tight hole can also be reamed with a 1.1 mm drill in a
pin vise.)

## 4. Assemble

1. **Measure the coils** first (test R1). Your shim is **1.0 + (4.5 − h)** mm for coil
   height h, rounded to the nearest printed size.
2. Solder two 10 cm leads to two 470 µH coils and to two 1 mH coils, on the side of each
   pad so the wire doesn't sit under the coil. Use a hot iron, quickly: the pads are on
   the coil's base. One of each pair is the centre coil, the other its right-hand
   neighbour.
3. **Coil base:** a shim in each pocket, then a coil; the collar holds it sideways. The
   wired 470 µH pair goes in the centre pocket and the one to its right, leads down
   through the slots under the pad ends and out the back, taped to the back of the base
   so the magnet can't lift the coil. The other 7 pockets get **unwired 1 mH** coils
   (every flap needs ferrite under it), glued for good: a drop on the pocket floor, the
   shim, a drop on the shim, then the coil.
4. **Flaps:** use the 3x1 flaps first. Lay three of them white face up in a column of
   the block, each between two fins with its rounded hinge edge on the hinge line.
   Straighten a rod by rolling it under a ruler, push it through the first fin, the
   three flaps and the other fins, and cut it with a few mm showing at each end. The rod
   also keeps each disc in its slot. Do the same for the other two columns.
5. Put the block on the coil base and screw it down from the top: M3 x 8 through each
   corner hole.
6. Stand the rig on its edge, hinges upright. Do every test this way.

To change to the other pair later (R10): unscrew the block, swap the two wired coils
for the 1 mH pair, pull the rods and put the 2x1 flaps in.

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
tests are on the device's web page and in Home Assistant. **Pulse width** goes up to
60 ms here: the boards' firmware stops at 40 ms, so a longer result is a finding for
Stage 1.

## 6. Tests

A **hard flip** turns a dot toward the colour all 8 of its neighbours already show
(their magnets hold it back); the other direction is easy. Count flips by eye. A flip
only counts if the flap **lands flat**: one left standing part-way is a miss (nothing
holds a flap mid-swing, so a pulse that ends too early leaves it there).

| test | how (multimeter / ESP32) | pass / record |
|---|---|---|
| R1 coils | calipers on 5 coils of each value (height, body, top flange). Multimeter Ω on each: touch the probes together first and subtract that reading | 1 mH: 5.5 Ω ±10 %; 470 µH lower. Record R and the **height of the tallest**: it sets your shim and, on the boards, the base height |
| R2 supply and current | "Supply minimum during last pulse" after a 40 ms pulse, then the same with **Both coils ON / OFF**. Then the multimeter on its 10 A range in the 5 V lead: **Hold centre 2 s** | ≥ 4.5 V at the driver (if lower: shorter leads or more capacitance). Coil current ~1.7 A (470 µH) or ~0.84 A (1 mH) |
| R3 first flip | set **Pulse width** to 30 ms, then Centre ON / OFF | the centre flap flips both ways and lies flat each time |
| R4 free flip | **Flips per sweep step** 10; **Run sweep** at 30 ms, then 2 ms shorter each time until a flip misses | **w_free** = the shortest width with 20/20. Model: ~12 ms (470 µH, 3x1); ~20-24 ms (1 mH, 2x1) |
| R5 **hard flip** | turn all 8 neighbours white by hand, then Run sweep from 40 ms down in 2 ms steps: the flips to white are the hard ones. Turn them black and do the same for the flips to black. **w_hard** = the longer of the two shortest widths with 10/10 hard flips. Then put the **0.5 Ω** resistor (1.2 Ω for 1 mH) in series with the centre coil, which drops its current to what a board gets at 4.5 V, and run 10 flips each way at 1.25 x w_hard, neighbours white and then black | pass: a w_hard exists, 1.25 x w_hard ≤ 60 ms, and 10/10 hard flips each way with the resistor. Model: w_hard ~24 ms (470 µH, 3x1); 32-50 ms (1 mH, 2x1) |
| R6 holding | flip the centre each way; stand the rig on each of its four edges in turn and tap the table firmly 10x on each | no flap moves. Model: the 3x1 flaps hold ~4x as hard as the 2x1 |
| R7 crosstalk | centre ON, press "Crosstalk test" (200 neighbour pulses); repeat with centre OFF | the centre never moves |
| R8 gap (centre coil) | repeat R5 on the centre with a shim 0.4 mm thinner (gap 2.0 mm) and 0.4 mm thicker (gap 1.2 mm) than yours, then R6 | record which gaps pass R5 and R6. `flap.coil_gap` = the middle of the passing range. A board's coils vary ±0.35 mm in height, so the range should be at least ~0.7 mm wide |
| R9 rod (centre column) | repeat R4 with brass and with 18 AWG copper (straightened) | the cheaper one, if it changes w_free by < 20 % → `pixel.axle_d` |
| R10 the other pair | swap in the 1 mH pair and the 2x1 flaps (end of assembly), rerun R2-R8 | compare the two pairs |
| R11 heating (centre flap, the pair you'd pick) | coil R (power off), **Heat test** (10 min of flips at the boards' busiest rate for one dot; **Stop heat test** ends it), R again within 10 s | ΔT = (R_after/R_before − 1) / 0.0039. Pass < 40 K. Stop early if the base near the coil softens. The rig has no hardware pulse limiter: stay with it while it runs |

**Choosing the pair:** keep the one that passes R5 (with the resistor) and R6 with the
most margin. If both pass, the 470 µH pair is the default (a firmer hold and shorter
pulses); the 1 mH pair draws half the current, so more dots flip at once on the same
supply. If neither passes R5, stop and send the results before buying anything else.

## 7. Before Stage 1

Send the numbers back: the coupon results (0.1-0.3), the coil part and the tallest
coil's height, the gap range from R8, the rod, the pair you kept and its w_hard. Then:

- `params.yaml` gets the numbers, and the flap and base are regenerated.
- The boards move each coil to its cell's centre, under the hinge (the octagon put it
  3 mm off-centre), and take the chosen coil. The frame becomes the flap base with fins.
- If 1.25 x w_hard is over 40 ms, the boards' firmware cap and pulse limiter are raised
  to match.

Next: [Stage 1, the 4x4 board](stage-1-board.md) (written for the octagon; it will be
updated for the flap with these results).
