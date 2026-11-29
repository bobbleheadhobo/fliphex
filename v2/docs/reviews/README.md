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
