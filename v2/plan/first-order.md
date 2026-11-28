# First order (Stages 0-1): about $35

Enough to build and test the first pixels in the 3x3 block, and to choose the coil,
magnet and axle before any PCB is ordered. Prices are snapshots from 2025-26
listings; re-check them, especially tariffs (see `cost-model.md`).

## Buy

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

## Print (filament you have)

From `mechanical/export/`, settings in `mechanical/README.md`:

1. `fit_coupon.3mf` (10 min). Run the fit tests and update `params.yaml`.
2. `plate_rotors_3x3_test.3mf`: white + black, **pauses at Z = 1.55 and 12.95 mm** for
   the magnets (~35 min on the P2S).
3. `plate_rotors_3x3_test_2x1mm.3mf`: the same rotors with pockets for the 2x1 discs,
   same pauses (for test 1.10).
4. `frame_test_block_3x3.3mf` (black) and `coil_base_test_block_3x3.3mf`.
5. `shim_*.stl`, a few of each (pick 1.0 mm to start).

## Wire (Stage 1)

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

Flash `firmware/esphome/stage1_pixel.yaml` (ESP32-S3; `stage1_pixel_c6.yaml` for a C6) and follow Stage 1 in `roadmap.md`.

## Second order (Stage 2), once Stage 1 has picked the coil

- JLCPCB: `electronics/pcb/block_4x4/fab/fliphex_block_gerbers.zip`, 5 pcs, 1.6 mm,
  plus SMT assembly (top side) with `*_bom_jlc.csv` and `*_cpl_jlc.csv`. Assemble 2 of
  the 5 boards to save parts. Change the coil line in the BOM if Stage 1 picked 470 or
  330 µH.
- Hand parts: 2x 2x4 pin headers, 1x 2-pin 5.08 mm screw terminal, 1x 1000 µF.
