# Stage 1: the 4x4 board (about $60-75)

Sixteen dots on a small factory-assembled board: the same circuit as the 16x16
module, with the coil Stage 0 picked. It tests what the rig couldn't: the MOSFET
drivers, the diodes, the shift-register chain, the pulse limiter, several coils per
pulse and the firmware, first one dot at a time and then as an array.

Order it once Stage 0 has picked the coil and the gap, and the board files and prints
have been regenerated with them. Power rules and the controller pins:
[electronics/README.md](../electronics/README.md#power-and-wiring-rules).

## 1. Order

### JLCPCB (~$55-70 delivered)

Files in `electronics/pcb/block_4x4/fab/`:

1. **Check stock first.** Search JLCPCB's parts library for the coil (C2826674 for 1 mH;
   one check showed only 34 in stock, and 2 boards need 32 plus spares) and the
   74HC132PW (C8135). If one is short, pre-order it in JLC's parts manager, or ask for
   the files to be regenerated with a second-source part.
2. Upload `fliphex_block_gerbers.zip`: **4 layers**, 1.6 mm, JLC's default stackup,
   **5 boards**, any colour, tented vias.
3. Turn on **PCB Assembly**: economic, top side, **assemble 2 boards**.
4. Upload `fliphex_block_bom_jlc.csv` and `fliphex_block_cpl_jlc.csv`, which place the
   coil Stage 0 picked. If Stage 0 left two coil values too close to call, use the
   `_no_coils` versions instead, assemble 3 boards, and solder one coil value per board.
5. In the placement preview, check against the silkscreen:
   - pin 1 of every 74HC595, the 74HC132 and the five-pin buffers (UB1-UB6);
   - the three-pin MOSFETs (Q...);
   - **every diode's cathode band** (D..., K..., DLIM1): a reversed clamp diode shorts
     +5V to GND on the first pulse;
   - all 16 coils turned the same way (a coil turned 180° flips its dot the wrong way).

   If a part is out of stock, pick an in-stock part with the same package and value.
6. Pay with duties included (DDP).

### Hand parts (~$5)

| item | qty | for |
|---|---:|---|
| 1000 µF **10 V** electrolytic, radial **8 mm**, **3.5 mm** pitch (16 V parts are usually 10 mm / 5 mm and don't fit) | 3 | C1 on each board |
| 2x4 pin header, 2.54 mm | 6 | J1 and J2 on each board |
| 2-pin screw terminal, 5.08 mm | 3 | J3 (5 V in) on each board |
| M3 x 5 screws | 9 | board to frame |
| 3x1 mm magnets, brass rod | as needed | 16 rotors take 32 magnets |

The barrel adapter, fuse, coils and magnets from Stage 0 carry over.

## 2. Print

From `mechanical/export/`, regenerated with Stage 0's numbers:

1. `frame_density_block_4x4.3mf` (black).
2. `plate_halves_on_4x4_block.3mf` and `plate_halves_off_4x4_block.3mf`, then magnets and
   halves as for the rig.

If Stage 0 left the gap or the magnet size open, `python3 mechanical/cad/build.py
--extras` also makes 4x4 frames at gaps 0.4 and 0.8 mm and 4x4 plates for the 2x1
discs, and test 1.5 is repeated with them.

## 3. Assemble

1. **Inspect the board.** Coils straight, flat and all turned the same way, diode stripes
   all the same way within a row, no solder bridges on the TSSOP chips. Multimeter:
   **+5V to GND > 1 kΩ**.
2. **Only for a board ordered without coils:** solder the 16 coils on the front
   (L0000-L0303), 2 pads each, all turned the same way (match any marking on the
   coils). Tin one pad, hold the coil square and centred, reflow that pad, then solder
   the other.
3. **Back parts:** J1 and J2 (2x4 headers), J3 (screw terminal) and C1 (1000 µF; the
   stripe is minus, to GND). The back is labelled: J1 IN (from the ESP32), J2 OUT (to a
   next module), each header pin's signal, and +5V / GND at J3.
4. **Power up without rotors:** check the supply's polarity, then 5 V → 5 A fuse → J3,
   through the multimeter on its 10 A range: idle current < 20 mA. Wire the ESP32-S3 to
   J1 IN (pins in the electronics README; **J1 pin 1 stays unconnected**, the ESP32 runs
   from its own USB cable). Optional supply monitor: 5 V -- 100 k --+-- 47 k -- GND,
   midpoint to GPIO4.
5. Flash `firmware/esphome/fliphex_block4x4.yaml` with `coil_ohms` set to R1's value, and
   check the log: "Size: 4x4". Scene `checker`: a loose disc magnet held over a coil
   should jump when the coil fires.
6. **Frame and rotors:** set the frame on the front, bosses on the board's holes. Drop 4
   rotors into each row, white face forward, stop groove on the right, and push a rod
   through from the side; each rotor should swing freely between its stops. Cut the
   rods flush. Screw the board to the frame from the back (M3 x 5).

## 4. Tests

Everything runs from Home Assistant (**Developer tools → Actions**: `test_pixel`,
`set_pixel`) or the device's web page. The driver module on the rig gives a coil a
little more current than the board (~0.85 A vs ~0.75 A for 1 mH), so expect pulses up
to ~15 % longer than on the rig; a bigger difference points at the circuit.

| test | how | pass / record |
|---|---|---|
| 1.1 coil check | power off, multimeter Ω across the pads of one coil per row | within 10 % of R1 (the right part was placed) |
| 1.2 power-up | before power: Ω between +5V and GND on J3; then the multimeter (A) in series with 5 V, nothing flipping | > 1 kΩ; then < 20 mA idle |
| 1.3 first flip | `test_pixel` on dot (1,1), ON then OFF, 30 ms | it flips both ways and stops flat at its stop |
| 1.4 free-flip width | `test_pixel` on 4 dots at 40, 30, 24, 20, 16, 12, 8 ms, 10 flips each way | **w0** within ~15 % of R4; longer: check 1.7 |
| 1.5 **hard flip** | `set_pixel` the 8 neighbours of (1,1) to the colour it will flip to (they stay set in the `manual` scene); flip (1,1) 20x each way with `test_pixel` at 1.5 x w0; repeat for (2,2) | 40/40 each. If R5 passed but this fails: check 1.7, then try the 2x1 rotors |
| 1.6 holding | tilt the board 90° each way, tap the table firmly 10x | no dot moves |
| 1.7 supply dip | "Supply minimum (1 s)" while scenes `all_on` and `all_off` alternate with Coils per pulse = 4 | ≥ 4.5 V at the board, no missed dots. If lower, shorter or thicker supply leads |
| 1.8 heating | coil R across its pads (power off), 5 min of scene `life`, power off and R again within 10 s | ΔT = (R_after/R_before − 1) / 0.0039. Pass < 30 K |
| 1.9 every dot, both ways | scene `all_on`, then `all_off`, then `checker` | every dot follows; none twitches when not addressed |
| 1.10 pulse limiter | **Limiter test (PULSE high 2 s)** with the multimeter (A) in the 5 V lead | back to idle current within ~1 s: the hardware limiter cut the coil although PULSE stayed high |
| 1.11 crosstalk in an array | scene `life` for 1 h, then **Resync all dots** | the resync flips nothing visible (no dot was wrong) |
| 1.12 hard case in an array | all ON, then turn one corner, one edge and one centre dot OFF and ON 20x | 60/60 each |
| 1.13 calibration | calibration steps 1-5 in the firmware README | widths saved, and they survive a reboot |

If Stage 0 left the gap, the axle or the magnet size open, repeat R8-R10 here on the
board (the `--extras` prints above), with 1.4 and 1.5 as the measures.

## 5. Before Stage 2

Send back anything that changed; the 16x16 module files are regenerated with it.

Next: [Stage 2, the first module](stage-2-module.md).
