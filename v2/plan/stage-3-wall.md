# Stage 3: the wall (about $63-69 per module)

Fourteen more modules, built like the first, ordered in batches of five, joined edge
to edge into a 5 x 3 wall (1.20 x 0.72 m, 80 x 48 dots) and hung on a French cleat.

## How the modules join

- Modules butt edge to edge. The seams look like the rest of the grid because the edge
  walls and ribs are half thickness. The boards sit 0.15 mm inside each module outline.
- **Joiners** (`joiner.3mf`) go across each seam on the back, screwed into the board
  holes next to the seam with M3 x 8. Those holes are 11.5 mm from one edge and 18.5 mm
  from the other, so the joiner's arrow points at the right or lower module.
- **Hangers** (`hanger.3mf`) screw to the top row of modules and hook over a 45° French
  cleat on the wall: wood cut at 45°, or the printed `cleat_240mm_printable.3mf`. Each
  5-module row weighs ~2.7 kg (≈0.53 kg per module) [calc]. Lower rows hang from the
  joiners; add a second cleat under the bottom row if the wall flexes.
- Leave ~22 mm behind the boards for the headers, the power wires and the ESP32.

## Adding a module

1. Build and test it on its own first (Stage 2, steps 1-8).
2. **Chain:** a 2x4 cable (≤ 30 cm) from the last module's J2 to the new module's J1.
   Follow a serpentine: row 1 left to right, row 2 right to left, and so on.
3. **Power:** connect its J3 to the 16 AWG pair of that wall row (red +5 V, black GND).
4. **YAML:** append `- { x: <col>, y: <row> }` in chain order (in dots: module n of row r
   at x = 16·n, y = 16·r); add `rotated: true` if you mounted it upside down. Then
   `esphome run fliphex.yaml` (over Wi-Fi).
5. **Mechanics:** screw joiner plates across the seams to its neighbours. For the top
   row, screw two hangers to the top joiner holes and hang them on the cleat.
6. **Check:** **Resync all dots**, then a `text` message that crosses the seam.

## Mounting

1. Mark a level line. Screw one cleat per module row to studs or wall anchors, 240 mm
   apart vertically, the top cleat about 12 mm below the display's top edge.
2. Hang the top row first, joined edge to edge, then add the lower rows from the
   joiners. If a lower row sags, add a cleat under it.
3. Run the two power wires along the back of each row to the 5 V 10 A supply (through
   the fuse). Keep the ESP32 at module 0. It can run from J1 pin 1 once its USB cable
   is out for good; until then leave pin 1 unconnected.
4. `supply_amps` is the supply's rating ("10"): the firmware caps the coils per pulse by
   current (about 10 with 1 mH coils, 4 with 330 µH), under the Coils per pulse setting.

## Tests

| test | pass |
|---|---|
| 3.1 chain order: press **Identify modules**, and each module shows its outline and chain index (0 next to the ESP32) | the indices run in your serpentine order; every outline sits on its own module |
| 3.2 seams | the gap at each seam matches the grid by eye; the step between faces is < 0.5 mm |
| 3.3 power at the far end: the multimeter on the last module's J3 during `checker` with Coils per pulse = 8 | ≥ 4.6 V average |
| 3.4 48 h of scene rotation on the full wall | as 2.3 |
