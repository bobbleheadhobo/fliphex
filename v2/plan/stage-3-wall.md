# Stage 3: the wall (about $63-69 per module)

> **Written for the octagon rotor.** The pixel is now a hinged flap ([decision 42](../docs/decision-log.md));
> this page will be updated with [Stage 0](stage-0-rig.md)'s results before anything here is ordered.

Fourteen more modules, built like the first, ordered in batches of five, joined edge
to edge into a 5 x 3 wall (1.20 x 0.72 m, 80 x 48 dots) and hung on a French cleat.

## How the modules join

- Modules butt edge to edge. The seams look like the rest of the grid because the edge
  walls and ribs are half thickness. The boards sit 0.15 mm inside each module outline.
- **Joiners** (`joiner.3mf`) go across each seam on the back, screwed into the board
  holes next to the seam with M3 x 8. The two holes are 30 mm apart and the plate fits
  either way round.
- **Hangers** (`hanger.3mf`) screw to the top row of modules and hook over one 45°
  French cleat on the wall: wood cut at 45°, or the printed `cleat_240mm_printable.3mf`.
  The whole wall weighs ~8 kg (≈0.53 kg per module) [calc]; the lower rows hang from
  the top row through the joiners.
- **Standoffs** (`standoff.3mf`) screw into the bottom row's free joiner holes and rest
  on the wall, so the bottom edge stands as far off the wall as the hooks hold the top
  (without them the wall tilts until headers or C1 touch the wall).
- Print the wall's frames, joiners, hangers and standoffs in **PETG**: PLA slowly
  creeps under a constant load.
- Leave ~22 mm behind the boards for the headers, the power wires and the ESP32.

## Adding a module

1. Build and test it on its own first (Stage 2, steps 1-8).
2. **Chain:** a 2x4 cable (≤ 30 cm) from the last module's J2 to the new module's J1.
   Follow a serpentine: row 1 left to right, row 2 right to left, and so on.
3. **Power:** connect its J3 to the 16 AWG pair of that wall row (red +5 V, black GND).
4. **YAML:** append `- { x: <col>, y: <row> }` in chain order (in dots: module n of row r
   at x = 16·n, y = 16·r); add `rotated: true` if you mounted it upside down. Then
   `esphome run flipflaps.yaml` (over Wi-Fi).
5. **Mechanics:** screw joiner plates across the seams to its neighbours. For the top
   row, screw two hangers to the top joiner holes and hang them on the cleat; for the
   bottom row, a standoff into each free bottom joiner hole.
6. **Check:** **Resync all dots**, then a `text` message that crosses the seam.

## Mounting

1. Mark a level line. Screw one cleat to studs or wall anchors, about 12 mm below the
   display's top edge.
2. Hang the top row first, joined edge to edge, then add the lower rows from the
   joiners, and screw a standoff (M3 x 8) into each free joiner hole along the bottom
   edge.
3. Run the two power wires along the back of each row to the 5 V 10 A supply (through
   the fuse). Keep the ESP32 at module 0. It can run from J1 pin 1 once its USB cable
   is out for good; until then leave pin 1 unconnected.
4. `supply_amps` is the smaller of the supply's and the fuse's rating ("5"): the
   firmware caps the coils per pulse by current (about 5 with 1 mH coils, 2 with
   470 µH), under the Coils per pulse setting.

## Tests

| test | pass |
|---|---|
| 3.1 chain order: press **Identify modules**, and each module shows its outline and chain index (0 next to the ESP32) | the indices run in your serpentine order; every outline sits on its own module |
| 3.2 seams | the gap at each seam matches the grid by eye; the step between faces is < 0.5 mm |
| 3.3 power at the far end: the multimeter on the last module's J3 during `checker` with Coils per pulse = 8 | ≥ 4.6 V average |
| 3.4 48 h of scene rotation on the full wall | as 2.3 |
