# First order (Stages 0-1): about $85-100

**Route (decision 25):** the first dots are tested on the real 4x4 board. JLCPCB
assembles it **without the coils**, and you solder the coils yourself (2 joints each),
so Stage 1 can still compare coil values. The same boards then carry Stage 2. A cheaper
hand-wired rig (~$35) that tests one coil before any board is ordered is described at
the end, as an alternative.

Prices are snapshots from 2025-26 listings; re-check them, especially tariffs
(see `cost-model.md`).

## 1. JLCPCB: the 4x4 board, assembled without coils (~$50-60 delivered)

Files in `electronics/pcb/block_4x4/fab/`:

1. Upload `fliphex_block_gerbers.zip`: 2 layers, 1.6 mm, **5 boards**, any colour.
2. Turn on **PCB Assembly**: economic, top side, **assemble 3 boards** (one per coil
   value in case the first one is too weak).
3. Upload **`fliphex_block_bom_jlc_no_coils.csv`** and **`fliphex_block_cpl_jlc_no_coils.csv`**.
   The 16 coil positions (L0000-L0303) stay empty.
4. In the placement preview, check that pin 1 of every 74HC595, the 74HC132 and the
   SOT-23 parts matches the dot on the silkscreen. If a part is out of stock, pick an
   in-stock part with the same package and value.
5. Pay with duties included (DDP).

## 2. Loose parts (~$30-40)

| # | item | qty | where (US-friendly first) | ~$ | why |
|---|---|---:|---|---:|---|
| 1 | **CD54 1 mH** unshielded SMD drum inductor (DMBJ CD54-102M, 5.5 Ω) | 40 | LCSC **C2826674** (~$0.08 each at 5+, ~$0.04 at 3,000+; stock was low at one check) | 3.20 | default coil: one full board plus spares |
| 2 | **CD54 470 µH** (XR XRCD54-471K, same 5.8 x 5.2 mm size) | 20 | LCSC **C5289437** | 1.60 | second board, if 1 mH fails the hard flip |
| 3 | **CD54 330 µH** (DMBJ CD54-331M) | 20 | LCSC **C2826671** (or zoomdo CD54-331M, C49230820) | 1.60 | third board, ~2 A at 5 V |
| 4 | **N35 disc magnets 3 x 1 mm**, magnetised through the thickness | 200 | AliExpress ("3x1mm neodymium", ~$3-5) or Amazon (~$8-11) | 5 | the dot magnets (2 per dot) |
| 5 | N35 disc magnets 2 x 1 mm | 100 | same | 3 | smaller-magnet test (1.10) |
| 6 | **Brass rod 1.0 mm**, K&S #9861 (5 x 300 mm) | 1 pack | US hobby shops / Amazon | 4 | axles |
| 7 | 18 AWG solid bare copper wire | small spool | hardware store / Amazon | 6 | cheaper axle candidate (1.9) |
| 8 | **USB-C 5 V breakout** with the 5.1 kΩ CC resistors on board | 2 | Amazon / AliExpress | 3 | power from any USB-C charger (without CC resistors a charger gives no power) |
| 9 | 1000 µF 10-16 V electrolytic, radial 8 mm, 3.5 mm pitch | 3 | any | 1 | C1 on each board |
| 10 | 2x4 pin header, 2.54 mm | 6 | any | 1 | J1/J2 on each board |
| 11 | 2-pin screw terminal, 5.08 mm | 3 | any | 1 | J3 (5 V in) on each board |
| 12 | resistors 10 k, 100 k, 47 k | 1 each | any kit | - | PULSE pull-down; supply monitor divider |
| 13 | Dupont jumper wires (female-female) | ~8 | probably owned | - | ESP32-S3 to J1 |
| 14 | M3 x 8 screws | 6 | probably owned | - | frame to board |
| 15 | digital calipers | 1 | anywhere | 15 | recommended: coil and print measurements |

**LCSC note:** the coils cost a few dollars, but LCSC charges shipping (~$8-20) and US
duties may be billed on arrival. The same coils sell on AliExpress in 50-100 packs
("CD54 1mH", "CD54 470uH", "CD54 330uH") with duties included. The land pattern is the
same. Or add them to the JLCPCB order as loose parts, so they ship with the boards.

## 3. Print (filament you have)

From `mechanical/export/`, settings in `mechanical/README.md`:

1. `fit_coupon.3mf` (10 min). Run the fit tests; send the results, and `params.yaml`
   and the prints below get regenerated.
2. `frame_density_block_4x4.3mf` (black): the frame at the design gap (0.6 mm).
   `frame_density_block_4x4_gap0.4.3mf` and `_gap0.8.3mf` come later, for test 1.8.
3. `plate_rotors_4x4_block.3mf`: 16 rotors, white + black, **pauses at Z = 1.55 and
   12.95 mm** for the magnets. `plate_rotors_4x4_block_2x1mm.3mf`: the same rotors for
   the 2x1 discs (test 1.10).

## 4. Assemble and wire

- Solder J1, J2 (2x4 headers), J3 (screw terminal) and C1 (1000 µF, mind the polarity)
  on the back of each assembled board.
- Solder 16 **1 mH** coils onto one board (L0000-L0303; 2 pads each, no polarity).
  Keep the 470 µH and 330 µH coils for the other boards until test 1.5 asks for them.
- Wire the ESP32-S3 to J1 as in `electronics/README.md` (DATA 11, CLK 12, LATCH 10,
  POL 13, PULSE 14, plus 10 k from PULSE to GND on the ESP side). USB-C breakout to J3.
- Optional supply monitor: 5 V -- 100 k --+-- 47 k -- GND, midpoint to GPIO4.
- Flash `firmware/esphome/fliphex_block4x4.yaml` and follow Stage 1 in `roadmap.md`.

## Alternative: hand-wired 3x3 rig before any board (~$35)

Tests one coil at a time on loose parts with a DRV8833 driver, before any board is
ordered. Coils press in and swap in a minute, and a 9 V test is possible; it does not
test the circuit. Use this if you would rather spend $35 to check the physics before
ordering boards.

### Buy

| # | item | qty | where (US-friendly first) | ~$ | why |
|---|---|---:|---|---:|---|
| 1 | **CD54 1 mH** unshielded SMD drum inductor (DMBJ CD54-102M, 5.5 Ω) | 20 | LCSC **C2826674** (~$0.08 each at 5+, ~$0.04 at 3,000+; stock was low at one check) | 1.60 | default coil |
| 2 | **CD54 330 µH** (DMBJ CD54-331M) | 10 | LCSC **C2826671** (or zoomdo CD54-331M, C49230820) | 0.80 | ~2 A at 5 V, if the hard flip fails |
| 3 | **CD54 470 µH** (XR XRCD54-471K, same 5.8 x 5.2 mm size; DMBJ's CD54-471M has no LCSC listing) | 10 | LCSC **C5289437** | 0.80 | middle option |
| 4 | **N35 disc magnets 3 x 1 mm**, axially magnetised | 200 | AliExpress ("3x1mm neodymium", ~$3-5) or Amazon (~$8-11) | 5 | the dot magnets (2 per dot) |
| 5 | N35 disc magnets 2 x 1 mm | 100 | same | 3 | smaller-magnet test (roadmap 1.10); the sim says they fix a failed hard flip without a bigger coil |
| 6 | **Brass rod 1.0 mm**, K&S #9861 (5 x 300 mm) | 1 pack | US hobby shops / Amazon | 4 | prototype axle |
| 7 | 18 AWG solid bare copper wire | 1 small spool | hardware store / Amazon | 6 | cheaper axle candidate |
| 8 | **DRV8833 dual H-bridge module** | 2 (sold in 4-5 packs) | Amazon / eBay | 8 | drives 2 coils, both directions, no PCB needed |
| 9 | **USB-C 5 V breakout** (with 5.1 k CC resistors) | 2 | Amazon / AliExpress | 3 | power from any USB-C charger |
| 10 | 1000 µF 10 V electrolytic | 3 | any | 1 | rides through the pulse current |
| 11 | resistors 100 k + 47 k | 1 each | any kit | - | ESP32 supply monitor |
| 12 | USB-C PD trigger, 9 V (ZY12PDN class) | 1 | eBay/Amazon (~$3-6) | 4 | optional: tests the 1 mH coil at ~1.4 A via the DRV8833 (max 10.8 V) |
| | Dupont jumpers, M3 x 8 screws (6) | | probably owned | | |

**LCSC note:** items 1-3 cost under $3, but LCSC charges shipping (~$8-20) and US duties
may be billed on arrival. The same coils sell on AliExpress in 50-100 packs (search
"CD54 1mH") with duties included at checkout. Either works; the land pattern is the
same. If you order the 4x4 boards at the same time, JLCPCB can ship LCSC parts with
the board order.

### Print

From `mechanical/export/`, settings in `mechanical/README.md`:

1. `fit_coupon.3mf` (10 min). Run the fit tests and update `params.yaml`.
2. `plate_rotors_3x3_test.3mf`: white + black, **pauses at Z = 1.55 and 12.95 mm** for
   the magnets (~35 min on the P2S).
3. `plate_rotors_3x3_test_2x1mm.3mf`: the same rotors with pockets for the 2x1 discs,
   same pauses (for test 1.10).
4. `frame_test_block_3x3.3mf` (black) and `coil_base_test_block_3x3.3mf`.
5. `shim_*.stl`, a few of each (pick 1.0 mm to start).

### Wire

```
USB-C 5 V ──┬── 1000 µF ──┬── DRV8833 module VCC (= motor supply VM, 2.7-10.8 V)
            │             └── GND ── ESP32 GND
            └── 100k ─┬─ 47k ── GND
                      └── ESP32 ADC pin (supply monitor: S3 GPIO4, C6 GPIO2)

ESP32-S3 GPIO5 → IN1 (AIN1)    GPIO6 → IN2 (AIN2)    OUT1/OUT2 → centre coil
ESP32-S3 GPIO7 → IN3 (BIN1)    GPIO15 → IN4 (BIN2)   OUT3/OUT4 → neighbour coil
  (ESP32-C6 instead: GPIO18, 19, 20, 21, and stage1_pixel_c6.yaml)
DRV8833 EEP/SLP (nSLEEP): to ESP32 3V3 if the module doesn't pull it up itself
ESP32 powered from its own USB port (or 5V pin from the same breakout)
```

Never connect the ESP32's 3.3 V to the module's VCC pin. On these modules VCC is the
coil supply.

Flash `firmware/esphome/stage1_pixel.yaml` (ESP32-S3; `stage1_pixel_c6.yaml` for a C6) and follow the hand-wired Stage 1 in `roadmap.md`.

Then order the 4x4 boards fully assembled with the coil Stage 1 picked: JLCPCB with
`fliphex_block_gerbers.zip`, `fliphex_block_bom_jlc.csv` and `fliphex_block_cpl_jlc.csv`
(change the coil line in the BOM if it picked 470 or 330 µH), plus the hand parts above.
