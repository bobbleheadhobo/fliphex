# Prototypes: two pixels with real on/off states

The demo octagon ([demo_cube](../demo_cube/README.md)) showed that the octagon rotor has
no physical on/off state: it rocks back and forth after a flip, and the stop groove
can't fix that ([decision 40](../docs/decision-log.md)). These two designs replace it.
Each one rests against something solid that its magnet pulls it onto:

| **Hinged flap** | **Seated rotor** |
|---|---|
| ![flap](renders/flap_prototype.png) | ![seated rotor](renders/seated_rotor_prototype.png) |
| A flap half the width of the cell turns over like a page and lies flat on the base either way. The uncovered half of the base is coloured, so the whole cell changes colour. One magnet, next to the hinge. | A deep rotor with two flat faces and round sides. Its axle sits in a short slot, so the rotor drops onto a flat face, like a pencil lying on a table. Two magnets, set off-centre so the coil's push turns it. |

Colton's last Fliphex parts (`Rev3/Mechanical NX/dev_halfhex*`) were half-hexagon
hinged flaps. The flap here is the same idea, square, with the magnet moved next to the
hinge so a single coil reaches it in both states.

Both are **demo size**, built for the parts already on the bench: **5 mm cube magnets**,
the **relay coil** from the octagon demo, and **0.7 mm (21 AWG) copper wire**. They test
the mechanics (does it flip, does it land and stay without rocking), not the real
coil or the real magnets. Whichever works best gets a real-size version for the 3x1 mm
discs and the CD54 coil, and [Stage 0](../plan/stage-0-rig.md) is rewritten around it.
Until then, don't order the Stage 0 parts.

**What the design review found** ([details](../docs/reviews/README.md#prototype-review-2026-11-30)):

- **The flap looks sound.** At real size it works with the coil a little farther back
  than the rotor's (~1.5 mm under the base) and with 3x1 discs on the 470 µH coil, or 2x1
  discs on 1 mH.
- **The seated rotor has a deeper problem.** To leave its flat it has to be lifted, so
  the coil must overpower the magnet's whole pull on the iron, not just turn it. At real
  size that only works in a narrow band of coil gaps, about as wide as the coils' own
  height tolerance. It's still worth printing to see how it moves and lands, but the
  flap is the stronger candidate.
- **The 5 mm cubes are far stronger than the real discs**, so the relay can only flip
  these prototypes in a narrow band of distances (test 3), and only standing up as in a
  wall. Closer is worse, not better.

## Results so far

- **2026-11-30, flap, test 1 (hand magnet):** flips both ways and lands well, better than
  the octagon demo.
- **2026-11-30, flap, test 3 (relay):** no effect, with the stand flat on the table and the
  relay as close under the plate as it would go. The review predicted this: lying flat,
  the flap's weight outweighs the relay's push, and close up the relay's iron core holds
  the cube. The relay's top may also have faced the plate rather than its coil end.
- Seated rotor: not tried yet.

## You need

- 3 cube magnets for the prototypes (1 for the flap, 2 for the rotor), plus a spare to
  test with
- 2 pieces of the copper wire, 40 mm each
- the relay with its armature and contacts removed (see test 3), your 5 V supply with the fuse, and two wires (as
  in the octagon demo)
- a steel washer or a screw with a flat head (any steel, ~6-12 mm), and some tape
- a toothpick and a marker

## Print

All five files are in `export/`. Use the rotor-half settings from
[mechanical/README.md](../mechanical/README.md#printing-on-the-p2s): textured PEI and no
supports, at **0.15 mm layers** for the flaps and rotors. The cells and the stand print at
0.20 mm.

| file | what's in it | filament |
|---|---|---|
| `flaps.3mf` | 2 flaps (one spare) | white + black on the AMS: black below, white above |
| `flap_cell.3mf` | the flap's cell: plate and two end walls | black, with a white top on the plate's right half |
| `rotors.3mf` | 2 seated rotors (one spare) | white + black on the AMS: black below, white above |
| `rotor_cell.3mf` | the rotor's cell: plate and two slotted end walls | black |
| `test_stand.3mf` | the stand both cells drop into (four corner posts on a ring), and 3 spacers: 1, 2 and 3 mm | any (black) |

The moving parts and the cells are separate files on purpose: on one plate, the parts'
white layers and the cells' black walls would need a filament swap on every layer.

The two-colour parts are named `white` and `black` and set to filament 1 and filament 2.
If Bambu Studio loads them all in one colour, set each part named `white` to your white
filament in the object list. The flaps and rotors print with their black face on the
plate and change colour once, halfway up.

If you haven't yet, print `../demo_cube/export/cube_slot_test.3mf` first. The tunnels
here are 5.5 mm, its 2-notch slot. If the cube needs a bigger slot, change `FIT` in
`build_prototypes.py` and rebuild.

## Assemble

**The flap**

1. Find the cube's poles: the faces that snap flat onto another cube.
2. One end face of the flap has a square hole. Push the cube in with a toothpick, pole
   faces toward the flap's white and black faces (either way up), until it stops about
   5 mm in.
3. Set the flap between the end walls, its square hole against a wall. The wall keeps
   the cube in.
4. Push a wire through the wall, the flap's hinge edge and the other wall. Bend both ends
   down so it can't slide out.
5. Flick the flap over and back: it should swing freely and lie flat on either half.

**The rotor**

1. Stick the two cubes together and draw an arrow down one side across both, pointing up
   the stack. Pull them apart.
2. Lay the rotor black face down. Each end face has one square hole: one low (under the
   black face) and one high (under the white face).
3. Slide a cube into each hole with a toothpick until it stops in the middle. Keep the
   arrow on the face toward you, pointing **up, to the white face**, both times. The
   second cube should pull itself in toward the first one. If it pushes back out, it's
   the wrong way round.
4. Set the rotor between the end walls, push a wire through one wall's slot, the rotor
   and the other slot, and bend both ends down.
5. It should sit flat on either face and only turn if you lift it a little first.

**Both:**
- Drop the cell into the top of the stand.
- The notches in the plate's edges mark where the coil goes: under the point where lines
  between opposite notches cross. On the flap that's under the cube, near one end wall.
- Before you turn the stand on its side, tape the plate to the stand on two sides.

## Test

Do the tests on both prototypes and note what each does.

**1. A magnet in your hand.** Stand flat on the table. Hold the spare cube about 1 cm
under the notch cross, reaching in from the side, and turn it over and back.

- Each turn of the cube should flip the dot.
- Watch the landing: does it stay put, bounce once, or rock?
- On the rotor: does it lift, turn and sit down on its other face? Or does it stop short
  on its round side (too much friction), or roll past its flat?
- This test has no iron under the dot, so it only shows the motion. Tests 2 and 3 show
  whether the dot can be held and still be flipped.

**2. Landing on a latch, in the wall position.** Tape the steel washer or screw head to
the underside of the plate, under the notch cross. The steel stands in for the coil's
iron core. Turn the stand on its side the way a wall would hold the dot:

- flap: end walls at the top and bottom (hinge upright)
- rotor: end walls left and right (axle level), white face toward you

With a toothpick, push the dot just past halfway and let go. It should finish the turn
on its own, snap onto its face and stay there without rocking.

- On the rotor, watch whether it finishes the turn or stops on its round side: that's
  the friction question.
- The steel holds far harder than a real coil could flip, so this test is about the
  landing, not the holding.

Remove the steel afterwards.

**3. The relay as the coil (wall position only).** Lying flat on the table, gravity
holds both dots down harder than the relay can push, so this test only works with the
stand on its side.

1. **Find the magnetic end.** In this relay the coil lies on its side, so the iron
   core's round end is at the **end** of the coil, the end with the switch contacts, not
   on top. Pull the leftover hinged plate (the armature) and the contact springs off
   that end with pliers until the core's end is bare. Keep the two coil pins and the
   thin wires to them. Check it: with 5 V on, the bare end should grab a paperclip.
2. With the stand on its side, stand the relay upright on its pins, its bare core end
   facing the plate's underside under the notch cross. Turn it so its top (where the
   metal bracket runs) points at one of the end walls, not at one of the plate's halves;
   otherwise it pushes harder one way than the other. Put spacers between the core end
   and the plate to set the gap. Start with **6 mm** (all three spacers), and hold or
   tape the relay against them.
3. Touch its wires to the 5 V supply through the fuse for **half a second**. Swap the
   wires and touch again.
4. If nothing happens, take 1 mm out and try again, down to **2 mm**.

Closer isn't better. The iron core also holds the cube, and that hold grows faster than
the coil's push, so below ~2 mm the dot just stays put. The relay is a long shot with
cubes this strong. If it flips neither dot at any gap, that says more about the relay
and the cubes than about the designs. Note the gap where each one worked best.

**What to tell me** for each design:
- does it flip both ways;
- how it lands: stays, bounces once, or rocks;
- any stalls or rubbing;
- test 2: does it finish the turn on its own;
- test 3: did the relay flip it, and at what gap.

## Rebuild

`python3 prototypes/build_prototypes.py` (from `v2/`) regenerates `export/` and checks:

- the flap swings from one half to the other without touching the cell;
- the rotor sits flat on either face, can't turn without lifting, has no second resting
  place on its corner facets, and spins clear at the top of its slot;
- every cube slides in, and can't come back out past the end wall at any angle;
- both cells sit on the stand's posts, and a hand or the relay reaches the plate's underside.

Add `--render` to redraw `renders/`. The sizes are constants at the top of the file:

- **Flap:** 6.7 mm thick, 12 mm from hinge to edge, 22 mm long. The cube centre is
  4.6 mm from the hinge and 8.2 mm from the middle along it.
- **Rotor:** 20 mm round, flats 10.5 mm wide and 17 mm apart, 20 mm long. The axle drops
  1.5 mm as a flat sits down, and the cubes sit 2 mm off-centre.
- **Both:** the end walls have 0.4 mm thrust bosses around the axle, so a dot resting on
  its end wall rubs only near the axle, not on its whole end face.
