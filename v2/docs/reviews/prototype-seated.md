# Prototype review: seated rotor (2026-11-30)

The reviewer's own notes, as saved when a usage limit stopped it (all four areas covered, no final ranking). Triage: [README](README.md#prototype-review-2026-11-30). Scripts and results: `prototype-sims/seated/`.


Reviewer notes, saved as I go. Scratch work in reviews/seated_work/.

## Status
- [x] read README, build script, decision log, research README
- [x] build script runs in scratch copy; check_print ok on seated_rotor_prototype.3mf and test_stand.3mf
- [ ] geometry checks (profile, support function, print)
- [ ] magnetics: relay vs cube latch; friction vs drive near seat
- [ ] real-size scaling

## Findings (draft, unranked)

### F1 (showstopper candidate): the coil must REVERSE the latch force, not just out-torque it
- Mechanics: the rotor can only leave its seat by lifting its axle (by C = flat half-width per radian of turn).
  Generalised force to leave: Q_fwd = tau_x + C*Fz, Q_back = -tau_x + C*Fz; with the coil under the magnet
  tau_x ~ E*Fz, so Q_fwd = (E+C)Fz, Q_back = (C-E)Fz: both negative while Fz (net vertical force on the
  magnets) is downward. Lift straight up needs Fz > mg. => the coil's push must exceed the whole latch force.
  The octagon only had to beat the tangential detent torque at 10 deg; its axle took the normal force.
- Cross-check: my scene (seat.py) reproduces the octagon results: detent -36.7 vs -36.1 uNm at 10 deg,
  coil +58.2 vs +58.5 uNm at 0.79 A. In that same octagon case the net normal force with the coil pushing is
  still -12 mN (attractive): the octagon flips with the latch force never reversed. A seated rotor would not.
- Demo (5 mm cube, relay modelled as 4 mm iron core + 1700-2500 turns at 71 mA, with/without yoke), seated,
  cube 1.65 mm above plate underside + gap g (core top below plate underside):
    g=0: latch -917..-1012 mN, coil changes it by +198..+383 -> still -626..-752 mN (held)
    g=2: latch -181..-204, with push -39..-93 (held)
    g=4: latch -50..-59, with push -5..+24
    g=6: latch -17..-22, with push +8..+24
    g=8: latch -7..-9, with push +9..+18
  Rotor ~4.9 g (3.0 g PLA at 2 walls/15 % + 2 x 0.94 g cubes) = 48 mN; on a table it needs Fz > 0.73 mg = 35 mN
  to tip off its seat. => relay can't flip it on the table at any gap; in the wall orientation only at
  g ~ 5-8 mm with margin of 10-25 mN against ~14 mN slot friction (mu 0.3 x weight). README test 3 says put
  the core "as close as you can" and "nothing happens: add a spacer (closer)": that is the worst setting.
- Real size (3x1 disc, CD54 1 mH model from drum.py, R 7 / F 6 / E 1.5 / skin 0.45, coil under the magnet):
    gap 0.45 mm: latch -440 mN; push 0.8 A -> -288; 1.7 A -> -196 (held)
    gap 0.85: latch -182; 0.8 A -> -121; 1.7 A -> -78 (held)
    gap 1.25: latch -82; 0.8 A -> -42; 1.7 A -> -21 (held)
    gap 1.95: latch -24; 0.8 A -> +1; 1.7 A -> +12 (barely free; rotor weight ~9 mN)
  Coil offset scan y_c = -3..+4.5 mm at gaps 0.45/0.85: no position where the rest seat is stable AND
  0.8 or 1.7 A gives Q > 0. (y_c <= -1.5: seat already unstable at rest.)
- Rule of thumb (verified on the numbers): the seat holds while the net magnetic force on the rotor points
  down and its line of action y* = T/Fz falls inside the flat footprint |y*| < C. With the magnet over the
  coil, y* stays ~E for any current (T/Fz = 1.51 mm at E = 1.5), so only reversing Fz can release it.
- Rescue options tested (real size, R7/F6/E1.5, C 3.6):
  a) magnets magnetised parallel to the face (3x1 disc on edge, moment along y): coil acts by m x B torque.
     Seat stable at rest; gap 0.85: -0.8 A -> Q_back +32 (coil under magnet) / +81 (coil under axle);
     -1.7 A -> +89 / +136 uNm. gap 0.45: -0.8 A -> -34 / +41; -1.7 A -> +45 / +114. Latch Fz only 29-36 mN
     (0.85) / 76-86 mN (0.45), still 3-9x rotor weight. Only one polarity releases (set/reset kept).
  b) axial magnets, coil 3 mm from the magnet on the far side of the axle, wider flat C 4.1-5.6: a narrow
     window exists (C 4.6: rest Q_back -82, 0.8 A +51, 1.7 A +144 uNm) but margins ~ model error. Fragile.

### F2: end of the turn is friction-dominated with a near-vertical pull (owner's concern, verified)
- Profile support height h(theta) (prof.py): 8.5 seated -> 10 at 31.8 deg; DIP to 9.735 at 45 and 135 deg
  (the 45-deg corner chamfer is a 4.6 mm facet, 0.265 mm deep); 10 on the arc; corner pivot 148-180.
- Simple rule (vertical pull N on the magnet, axle held sideways by the slot): drive = N * (horizontal
  distance from contact point to magnet), friction = mu * N * h (h ~ R = 10). Needs >= mu*h ~ 3 mm.
  Over ~125-170 deg the magnet is only 0.8-3 mm from the contact -> rotor decelerates, must coast.
- Sim, demo, test 2 washer (10x1 mm steel under 1 mm skin, wall orientation): Q/(N h) = 0.11-0.17 over
  145-165 deg (i.e. it only keeps moving if mu < ~0.11). Work 90->180 deg: mu 0.2 +207 uJ, mu 0.3 -135 uJ
  (min at 175 deg), mu 0.4 -478 uJ. => with PLA-on-PLA it needs 140-480 uJ of momentum at 90 deg, or the
  toothpick has to push it nearly home. Test 2 "it should snap onto its face" may read as a failure.
- Sim, demo, relay at 6 mm (the only gap where it might start), coil on: drive/normal >= 0.45 throughout
  (the coil's broad field pulls the arriving cube forward), so no stall there; but total drive is tiny
  (lift 16 uJ + 65 uJ first half).
- Ratio is scale-free for the same proportions and pull direction: same stall zone at real size when the
  latch (coil off after a 12-40 ms pulse) is what pulls the dot home.
- CORRECTION to the rescue list: leaving the seat sideways (by torque) also has to beat sliding friction at the
  pivoting corner, mu*N*F (lever = axle height, 8.5 demo / 6 real).
- Full-path work budgets (an11.py; wall orientation; contact friction mu*N*h; coil on to angle X then off):
  * demo, cubes turned on edge, relay 1 mm: leaves the seat but stops at 35-60 deg for mu >= 0.2 (the
    departing cube's latch keeps 70-140 mN on the plate through the first 60 deg). Not a demo fix.
  * real, on-edge 3x1, gap 0.85, coil under axle, 1.7 A: completes for mu <= 0.4 only if the pulse ends
    by ~40 deg (KE at end 14-38 uJ); coil on past 60 deg -> stalls (coil torque parks it edge-on). 0.8 A:
    completes only for mu <= 0.2. Thin margins, before neighbours.
  * real, AXIAL (as designed), gap 1.95, coil under magnet, 1.7 A: latch reversed (+12 mN), rotor lifts,
    no friction in the first half; completes for mu <= 0.4 whatever the pulse end (KE 44-142 uJ).
- So the axial seated rotor has a WINDOW, set by the gap (disc face to ferrite):
    net push Fz at the seat (mN): gap 1.25: 0.8 A -42, 1.7 A -21 | 1.95: +1, +12 | 2.5: +7.6, +15.8 | 3.0: +8.3, +14.7
    latch at the same gaps: 82, 24, 10.7, 5.6 mN; seat hold ~ (C-E)*latch = 2.1 mm * latch.
  470 uH: works from ~1.8 mm (hold ~60 uNm) to ~2.5 (hold ~23 uNm). 1 mH: from ~2.2 mm (hold ~35) and
  push margin never above ~8 mN. CD54 height tol +-0.35 mm spans much of the window. Crosstalk 8 neighbours
  ~22 uNm (research README) ~ the hold at 2.5 mm.

### Other findings (prototype, tests, real size)
- Cube retention/orientation (cc.py): the two cubes attract ~0.5 N (on the back cube: -337 mN y, +362 mN z),
  so each sits against the inner sides of its tunnel (no rattle; E effectively ~1.75). Sliding a cube 1/2/4 mm
  toward the open end gives 81/149/216 mN back toward the closed end. A reversed cube is pushed OUT with the
  same force -> free polarity check for the README ("the second cube should pull itself in").
  Free travel along each tunnel is 7.6 mm (12.6 mm tunnel for a 5 mm cube); end wall is the backstop (cube
  could protrude 0.4 mm and rub the wall). Sound as is.
- Print (ovh.py, check_print): outer profile <= 45 deg overhang; flat roofs only over the two 5.5 mm tunnels and
  the 1.25 bore. White display face = 4 layers (0.6 mm) of top skin over the front tunnel's 5.5 mm bridge ->
  may show pillowing; and white face is a top surface while black face gets the PEI texture (mismatch).
  Cell plate: the 26 x 26 underside recess means the 1.0 mm skin is a 26 mm bridge (shared plate(); sag only
  changes the cube-core gap).
- Chamfer dip: 45-deg corner facets give 0.265 mm dip in h at 45/135 deg. Not a static trap in the washer sim
  (Q > 0 at 135) but costs drive at 135-148 where it is weakest. A 40-deg facet through the flat corner
  (|y| sin40 + |z| cos40 <= 9.898) halves the overhang benefit but cuts the dip to 0.10 mm (max overhang 50).
- Test 1 (hand magnet) will flip: no iron, ~0.11 N repulsion at 1 cm vs ~35 mN to tip off the seat. It cannot
  show F1 (no latch to beat) -> can give false confidence.
- Gravity, wall: CoM on the axle (CAD 0,0,0); no gravity torque. Weight 48 mN on the slot side -> ~14 mN slot
  friction against lifting, which matters only for the relay's tiny push margin.
- Overshoot (opinion): landing KE in the working real-size case 44-142 uJ vs ~40 uJ per 10 deg of rock past the
  flat with the coil on; the flat's impact absorbs much of it. Expect at most a small bounce. Much better damped
  than the octagon.
- Real-size: force-threshold means a longer pulse can't help a dot that won't start; only current (A-turns)
  and gap do. Per-dot pulse calibration loses most of its value. CD54 height tolerance +-0.35 mm ~ the whole
  0.7 mm gap window -> gap must be set per coil (plate skin pressed onto each coil top), not by the PCB.
