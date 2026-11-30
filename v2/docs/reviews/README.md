# Design review, 2026-11-29

Five independent reviewers checked the design at commit `afd3f60`, one area each
(the first run was cut off by a usage limit; a second set continued from the saved
findings with the briefs in `briefs.md`):

| file | area | outcome |
|---|---|---|
| `rotor.md` | the rotor halves: printing, clearances, magnets, assembly, stop groove, weight | all 8 findings applied (decision 37) |
| `structure.md` | frames, rig coil base, shims, fit coupon, joiners, hangers, cleat, frame-to-board fit | all 10 applied (decisions 37, 39) |
| `electronics.md` | circuit, both boards, JLCPCB BOM / CPL / gerbers | 7 of 8 applied (decision 36) |
| `firmware.md` | ESPHome component and configs, coil safety, pins, tests | all applied (decision 38) |
| `physics-plan.md` | flip physics with the current rotor, stage pages, buy lists, docs consistency | all applied, the buy list as the owner chose (decision 39) |

**Status: triaged and applied.** Each finding was checked before it was fixed; the
decision log (36-39) has the reasoning. Where a fix differs from the reviewer's:

- **Frame edge walls** (structure 1): Bambu Studio ignores print settings in a 3MF it
  didn't write, so the walls became 0.45 mm (one printable line) instead of setting
  Arachne in the file. Coupon test 0.7 checks it; Arachne stays the fallback.
- **Edge-wall stop bosses**: the thicker edge wall would have pushed its bosses 0.05 mm
  into the groove floor (found by `check_fit.py`), so they are 0.05 mm shorter.
- **Limiter vs firmware** (electronics 4, firmware 9): rather than a 28 ms firmware cap,
  the limiter resistor went from 68 k to 100 k (cut-off 55-190 ms) and the firmware caps
  at 40 ms, the same as the Pulse width number.
- **J1/J2 pin 1** (electronics 6): only J2's pin 1 is disconnected; J1's keeps +5V so the
  ESP32 can later run from module 0.
- **Bus widths** (electronics 2): 1.2 mm rows and 1.0 mm columns (the reviewer suggested
  ~1.4), within the room the routed boards leave; ~0.4 V at the far corner with 4 coils.
- **Duty-cycle limit** (firmware 8): 30 pulse widths of rest (≤ 1/31 duty) instead of 15,
  because the physics review found 4 flips/s already heats a coil 50-90 K on the rig.
- **Test procedures** (physics 13, firmware 5): a `sweep_pixel` action instead of a count
  on `test_pixel`.

Not done:

- **SOIC 74HC595** (electronics 7, ~$3 per order): a larger footprint in already tight
  cells; reconsider at order time if the part is still a JLC basic part.
- **A sliced-clearance checker** (rotor, "gap in the checkers"): the new fit coupon tests
  every clearance on the printer itself.
- **Stage 0 buy list:** hookup wire, a breadboard and calipers were not added (the owner
  has 21 AWG wire); the test resistors were.

## Prototype review, 2026-11-30

Two reviewers checked the two demo prototypes (`prototypes/`) at commit `5e70808`, one
each. A usage limit stopped both. The flap review had already written its final ranking;
the seated-rotor review had covered all four areas without a final ranking. Their notes
are in `prototype-flap.md` and `prototype-seated.md`, and their scripts and results in
`prototype-sims/` (kept as run, for the real-size design).

**Applied to the prototypes ([decision 41](../decision-log.md)):**

| finding | fix |
|---|---|
| The flap's cube could slide 9 mm along its tunnel, off the coil | Short tunnel at the end face: the cube sits between the tunnel's end and the end wall (≤1.1 mm play) |
| In the wall position a flap rests its whole end face on the lower wall: ~50 µN·m of friction against the relay's ~40 | 0.4 mm thrust bosses around the axle on every end wall (contact at r ≤ 1.5 mm, ~10 µN·m) |
| Test 3 told the owner to bring the relay closer, but close up the iron's hold on the cube grows faster than the coil's push, so the dot stays put. Lying flat, gravity alone beats the relay | Plates are solid (no recess). Test 3 runs in the wall position only, with spacers setting a 6 → 2 mm gap, and the relay's bracket turned toward an end wall |
| Test 2's washer holds 10-40x harder than any coil can flip, so "how firmly it holds" means nothing | Test 2 is now a landing test: push the dot past halfway and see whether it finishes on its own |
| The seated rotor's 45° corner facets leave a 0.27 mm dip at 45/135°, a small second resting place | 40° facets (0.10 mm, overhang ≤ 50°), checked in the build |
| A cell and its parts on one plate need an AMS swap on most layers (~25 for the flap, more for the rotor) | Five files: parts and cells on separate plates |
| A 0.45 mm white inlay over black reads grey | 1.0 mm |
| On its side, the cell falls out of the stand | Pocket 2.5 mm deep, plus tape (README) |
| Seated rotor polarity | README: the second cube pulls itself in; if it pushes out, it's backwards |
| Test 1 has no iron, so it can't show a dot that won't leave its latch | README says so |

**Recorded for the real-size design** (nothing real-size is drawn yet):

- **Flap, coil gap.** The coil top must sit ~1.2-1.6 mm below the base top, not 0.6 mm as
  for the rotor, because the latch grows faster than the push. Make the nominal ≥ 1.5 mm
  so the tallest CD54 (±0.35 mm) still clears 1.15 mm.
- **Flap, magnet and coil.** 3x1 on 1 mH fails the hard flip, all 8 neighbours already
  showing the target colour (the same verdict as decision 39 for the rotor).
  - 2x1 on 1 mH works, with 32-50 ms hard-case pulses (over the firmware's 40 ms clamp)
    and a weak 6 µN·m hold.
  - 3x1 on 470 µH works with 24 ms and holds 24 µN·m: the best margins.
- **Flap, pulse length.** Between ~45° and 135° nothing holds the flap, and with the
  hinge upright gravity doesn't finish the job either. A pulse that ends early leaves it
  standing out ~8 mm. Pulse until it's past ~150°, calibrate on "lands" rather than
  "moves", and keep pivot friction low. A bounce on landing is harmless.
- **Flap, disc retention.** A slot from the knuckle face, through the bore line, that
  the rod then blocks. No tall fins are needed between dots.
- **Flap, neighbours.** A neighbouring coil firing changes a held flap's torque by
  ≤ 4 µN·m: safe.
- **Seated rotor, the main problem.** Leaving the flat means lifting the axle, so the
  coil must reverse the net pull of the magnet on the iron, not just out-torque it as a
  pivot would need.
  - It works only for a disc-to-ferrite gap of ~1.8-2.5 mm on 470 µH, or ≥ 2.2 mm on
    1 mH with ≤ 8 mN to spare. The CD54's height tolerance spans most of that window, so
    each coil's gap would have to be set by hand.
  - A longer pulse can't help a dot that won't start.
  - With the coil off, the end of the turn is friction-dominated.
  - Magnets set on edge (moment along the face) were tried as a rescue; the margins
    were thin.
- **Verdict.** The review favours the flap. The seated rotor stays in the prototypes so
  the owner can see how it moves and lands.

**Not done:** the plate recess's 26 mm bridge (the plates are now solid); opinions on
the look (the ~2 mm step, the ~8 mm swing).
