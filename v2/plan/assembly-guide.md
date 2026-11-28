# Assembly guide

From parts to a working module, then to the wall. Mechanical details (print
settings, fit tests) are in `../mechanical/README.md`. Electrical details are in
`../electronics/README.md`.

## 0. The 3x3 loose-coil rig (Stage 0)

1. Print the fit coupon, set the clearances in `params.yaml`, and rebuild the CAD
   (`cd mechanical/cad && python3 build.py`), or send the results and it is done for you.
2. Print 9 rotors with the two magnet pauses: same marked face up at both pauses.
3. Solder two 10 cm leads to each coil you will drive (centre, plus one neighbour).
   Use a hot iron, quickly: the pads are on the coil's base.
4. Press a 1.0 mm shim, then a coil, into each pocket of the coil base. Put unwired
   coils in the other 7 pockets so every rotor has its ferrite. Feed the leads out the
   back holes.
5. Put the frame on the base. Drop the 9 rotors in, white face forward, pushing each
   straight back so the stop boss enters the notch in the end cap. Push a 1.0 mm rod
   through each row from the side and cut it flush.
6. Screw the base to the frame (M3 x 8, 3 places).
7. Wire up as in `first-order.md`, flash `rig_pixel.yaml`, and work through Stage 0
   (R1-R12) in `roadmap.md`. Swapping a coil: unscrew the base, pull the coil out of
   its pocket, press the next one in.

## A. The 4x4 board (Stages 1-2)

**Parts:** 1 assembled 4x4 board (coils placed by JLCPCB), 2 headers, 1 screw
terminal, 1 x 1000 µF, the 4x4 frame, 16 rotors, 4 rods of the chosen axle,
3 x M3 x 8 screws.

1. Make sure Stage 0's results are in `params.yaml` and the prints are rebuilt
   (`cd mechanical/cad && python3 build.py`).
2. Print `frame_density_block_4x4` and `plate_rotors_4x4_block`, with the two magnet
   pauses: same marked face up at both pauses.
3. **Inspect the board.** Coils straight and flat, diode stripes all the same way
   within a row, no solder bridges on the TSSOP chips. Multimeter: **+5V to GND > 1 kΩ**.
4. **Only for a board ordered without coils:** solder the 16 coils on the front
   (L0000-L0303): 2 pads each, no polarity. Tin one pad, hold the coil square and
   centred, reflow that pad, then solder the other.
5. **Solder the back parts:** J1 and J2 (2x4 headers), J3 (screw terminal) and C1
   (1000 µF; the stripe is minus, to GND).
6. **Power test:** 5 V into J3 through the multimeter on its 10 A range: idle current
   < 20 mA. Wire the ESP32-S3 to J1 (`electronics/README.md`, with 10 k from PULSE to
   GND), flash `fliphex_block4x4.yaml`, and check the log: "Size: 4x4".
7. **Coil test without rotors:** scene `checker`. A loose disc magnet held over a coil
   should jump when the coil fires.
8. **Frame and rotors:** set the frame on the front, bosses on the board's holes. Drop
   4 rotors into each row, white face forward, stop groove on the right, and push a rod
   through from the side; each rotor should swing freely between its stops. Cut the rods
   flush. Screw the board to the frame from the back (M3 x 8).
9. Work through Stages 1 and 2 in `roadmap.md`.

## B. A 16x16 module

**Parts:** 1 assembled coil PCB, 2 headers, 1 screw terminal, 1 x 1000 µF,
1 frame, 256 rotors (2 plates), 16 axle rods of 240 mm, 9 x M3 x 8 screws.

1. **Inspect the PCB.** Look at the coils (straight, flat) and the diode stripes (all the
   same way within a row), and check for solder bridges on the TSSOPs. Multimeter:
   **+5V to GND > 1 kΩ**.
2. **Solder the back parts:** J1 (IN) and J2 (OUT) 2x4 headers, J3 screw terminal and
   C1 1000 µF (watch polarity: the stripe is minus, to GND). All go on the back side.
3. **Power test before any rotor:** 5 V into J3 through the multimeter on its 10 A
   range. Idle current < 20 mA. Connect the ESP32 to J1, flash `fliphex.yaml` with one
   module, and watch the log: "Fliphex flip-dot display, Size: 16x16".
4. **Coil test without rotors:** select scene `checker`. Hold a loose disc magnet over
   a few coils; it should jump when the coil fires. Every coil fires every 3 s.
5. **Frame:** place it on the front so the 9 bosses sit on the 9 PCB holes.
6. **Rotors, row by row from the top:** set 16 rotors into the row with the white face
   forward and the stop groove on the right. Thread a 240 mm rod from the left through
   every wall and rotor. Flick each rotor: it must swing stop to stop. Bend the rod
   ends flush.
7. **Screws:** turn the module face down on a towel and drive M3 x 8 through the PCB
   holes into the bosses. Don't over-tighten (plastic thread).
8. **First light:** scene `all_on`, then `all_off`, then `checker`. Note any dot that
   doesn't follow (row, column). Usual causes: the rotor rubs a wall (re-seat it,
   check the rod), a reversed magnet (wrong colour both ways: use pixel invert or
   reprint that rotor), or a weak flip (calibration, see `../firmware/README.md`).
9. **Calibrate** (firmware README, steps 1-4) and save.

## C. Adding a module to the wall

1. Build and test the new module on its own first (B.1-B.9).
2. **Chain:** a 2x4 cable from the last module's J2 to the new module's J1. Follow
   the serpentine (row 1 left→right, row 2 right→left, ...).
3. **Power:** connect J3 to the 16 AWG bus of that wall row (red +5 V, black GND).
4. **YAML:** append `- { x: <col>, y: <row> }` in chain order (`x`/`y` in dots; module
   n of row r at x = 16·n, y = 16·r). Use `rotated: true` if you mounted it upside
   down. Then `esphome run fliphex.yaml` (OTA).
5. **Mechanics:** screw joiner plates across the seam to its neighbours (arrow
   toward the right/lower module). For the top row, screw two hangers to the top
   joiner holes and hang them on the cleat.
6. **Check:** `Resync all dots`, then a `text` message that crosses the seam.

## D. Mounting the wall

1. Mark a level line. Screw one cleat per module row to studs or wall anchors, 240 mm
   apart vertically, top cleat at the height of the display's top edge minus about 12 mm.
2. Hang the top row first, joined edge to edge, then add the lower rows from the
   joiners. If a lower row sags, add a cleat under it.
3. Run the two power wires along the back of each row to the 5 V 10 A supply.
   Keep the ESP32 at module 0 (it powers from J1 pin 1).
4. Set `max_parallel` to suit the supply: 8 for a 10 A brick with the 1 mH coils,
   about 5 with 330 µH coils.
