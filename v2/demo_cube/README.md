# Demo: flip a dot with parts on hand

> **Result:** the hand test flipped the rotor, but it rocks after every flip with no physical
> on/off state. The two designs that replace it are in [../prototypes](../prototypes/README.md).

A one-off demo, separate from the [stage plan](../plan/roadmap.md): it shows the
principle with what was already on the bench. It uses **5 mm cube magnets**, a
**5 V relay's coil** (SRD-05VDC-SL-C, opened) as the electromagnet, and **0.7 mm
(21 AWG) copper wire** as the axle. It tells you whether a coil pulse can swing the
rotor and whether the magnet holds it. It says nothing about the real coil, gap or
magnets; Stage 0 measures those.

The rotor here is bigger than the real one (17 mm across the flats and 20 mm long,
against 13.4 x 13.8 mm), because a 5 mm cube with its slot and roof doesn't fit
inside the real rotor. Otherwise it is the same design: two halves, slide-in magnet
tunnels, pins or axle-lock, and the stop groove.

## Print

From `export/`, at the rotor-half settings in
[mechanical/README.md](../mechanical/README.md#printing-on-the-p2s) (0.15 mm layers,
textured PEI, no supports):

1. `cube_slot_test.3mf` (~10 min) first: five slots built exactly like the rotor's,
   5.3 / 5.5 / 5.7 / 5.9 / 6.1 mm (1-5 notches on the back edge). The rotors use the
   **5.5 mm** one (2 notches). If the cube doesn't slide into it, set `FIT` in
   `build_demo.py` to the smallest slot that works, minus 5.0, and run it again.
2. `plate_halves_on_demo_cube5mm.3mf` in white and `plate_halves_off_demo_cube5mm.3mf`
   in black: the pin version, 4 rotors' worth.
3. `plate_halves_on_demo_cube5mm_axlelock.3mf` and `..._off_..._axlelock.3mf`: the
   axle-lock version, held together by the axle instead of glue on the pins.
4. `relay_demo_stand.3mf`: the stand, plus 5 spacer plates (0.5, 1, 2, 4 and 4 mm; the
   notches on a spacer's edge give its thickness: 1 = 0.5 mm, 2 = 1, 3 = 2, 4 = 4).

You only need one rotor of each kind; delete the extra halves before slicing if you
like (keep as many white halves as black).

## Assemble

1. **Magnets:** the same steps as the real rotor ([mechanical README](../mechanical/README.md),
   "Magnets into the halves"), with one cube per half: lay it at the tunnel's open end,
   push it to the closed end, ON halves marked face down, OFF halves marked face up,
   then check each half with your reference cube.
2. **Halves:** pins: press together (a drop of glue on the pins is fine here).
   Axle-lock: close them straight together; the wire then holds them.
3. **Into the stand:** white face up, push the rotor down between the posts so the
   small pin on one post slides up the short slot in the rotor's end and into the
   curved groove. Push the copper wire through post, rotor and post. The wire is loose
   in the 1.25 mm hole, which is fine for this. Copper isn't magnetic; a steel pin
   or drill bit would be pulled by the magnets.
4. Flick the rotor: it should swing freely between its two stops.

## Test 1: a magnet in your hand

1. Hold a spare cube about 2 cm under the rotor, below the magnet's spot (the cross on
   the base: 3 mm off-centre, toward the post with the pin).
2. One side of it pulls the rotor and holds it; turn it over and it pushes, and the
   rotor flips. Turn it back and the rotor flips back. If the rotor won't flip, or flips
   to the wrong face, one of its cubes is the wrong way round.
3. Hold a steel screw under it instead: the nearer cube clings to it in either
   position. That latch is what holds a real dot with no power.

Bring the cube in slowly. A 5 mm cube is strong, and up close it can pull the rotor
off the wire.

## Test 2: the relay as the coil

1. Multimeter Ω on the relay's pins: the two that read ~70 Ω are the coil (at 5 V,
   ~70 mA, safe to touch).
2. In this relay the coil lies on its side: the iron core's round end is at the **end**
   of the coil with the switch contacts, not on top. Pull the hinged plate (the
   armature) and the contact springs off that end until the core's end is bare, and
   stand the relay on its other end so the bare core end points up. With 5 V on, it
   should grab a paperclip.
3. Stand the relay on spacers with the core under the cross, about 4 mm below the
   rotor (the rotor's lowest point is 28.6 mm above the table).
4. Touch the coil's two wires to your 5 V supply, through the fuse, for half a second:
   the dot flips. Swap the wires and touch again: it flips back.
   - **Nothing happens:** add a spacer to bring the core closer.
   - **The cube snaps down to the core and stays:** take a spacer out.

## Rebuild

`python3 demo_cube/build_demo.py` (from `v2/`) regenerates everything in `export/`
from the main CAD with the demo's overrides, and checks that the halves close, the
cube slides in, and the rotor swings stop to stop in the stand.
