# Prototype review: hinged flap (2026-11-30)

The reviewer's own notes, as saved when a usage limit stopped it (after its final ranking). Triage: [README](README.md#prototype-review-2026-11-30). Scripts and results: `prototype-sims/flap/`.


Reviewer notes, saved as I go. Repo at commit 5e70808, branch claude/diy-flip-dots-display-b0s0an.
Scratch work: reviews/flap_work/

## Read so far
- prototypes/README.md, build_prototypes.py, renders, decision log 40, v2 README, demo_cube README.

## Findings (draft, unranked)

### F-a. Cube is free to slide 9 mm along its tunnel (verified, geometry)
- Tunnel runs x = -11.0 (mouth) to +2.6 (closed end), 13.6 mm; cube 5 mm; end wall 0.4 mm past the mouth.
  Cube centre can sit anywhere from x = +0.1 (over the coil) to x = -8.9 (against the end wall). geom.py.
- check_flap() only checks the cube can't LEAVE; nothing keeps it over the coil.
- Wall test (hinge upright): if the tunnel mouth end is at the bottom, gravity takes the cube ~9 mm off the
  coil/washer whenever the latch lets go (every flip). README doesn't say which end goes down.
- Repulsion at flip start also pushes the cube along x if the relay is a bit toward +x.
- Fix: a printed filler stick behind the cube (5.2 x 5.2 x ~8.8 mm) so the end wall holds the stick, the stick holds the cube.
  Or: say "tunnel mouth at the TOP" in test 2/3 (gravity then holds the cube at the closed end) -- weaker.

### F-b. Flap mass / gravity (calc, geom.py)
- Plastic 1718 mm3: 2.13 g solid, ~1.3 g at ~60 % effective. Cube 0.94 g. Total ~2.2-3.1 g.
- Flat-on-table gravity torque at rest: plastic 60-100 + cube 42 = ~100-140 uN.m. Coil has to lift this in tests 1/3 flat.
- Inertia about hinge ~0.86-1.27e-7 kg m2 (5x the octagon demo rotor class).

### F-c. Test 3 (relay) as written will most likely fail, and its troubleshooting points the wrong way (calc, flapsim.py)
Model: magsim soft iron (steel chi0 2000, Ms 1.6 T), relay core d4 x 12 mm + L-yoke, coil 1300 t x 71 mA = 93 A-t
(turns estimated: 70 ohm of 0.1 mm wire on a ~11 mm bobbin), 5 mm N35 cube at 4.575 mm from the hinge,
hinge 3.35 above plate top (flap resting on plate). tau_theta > 0 lifts the flap. Flip current = repel.
relay_gap.json / relay_sens.json:
| core top below plate top | latch @0deg | coil on @0deg | coil on @90deg |
| 1 mm (README: as close as possible) | -1186 | -714 | +76 |
| 2 mm | -654 | -288 | +66 |
| 3 mm | -378 | -96 | +56 |
| 4 mm | -228 | -9 | +49 |
| 6 mm | -92 | +42 | +37 |
| 8 mm | -42 | +44 | +28 |
Sensitivity at 1 mm: 2000 turns -460, 900 turns -859, core d5 -1149, N42 cube -916: always latched.
Latch is ~ m^2 (5 mm cube is 18x the 3x1 disc's moment); the coil term is ~ m*NI, so close up the latch wins.
- Flat on the table: gravity holds with ~100-140 uN.m (F-b); the relay's best start torque is ~45 (120 at 2000 t).
  => test 3 flat is not expected to flip at any spacer count.
- Wall position: flips only in a window with the core ~5-8 mm below the plate top (4-7 mm of air under the plate),
  start torque ~+30..45 uN.m, against knuckle-end friction (see F-d). Marginal.
- README test 3: "core as close to the plate's underside as you can get it" + "Nothing happens: add a spacer to bring
  the core closer" -> drives the owner deeper into the latched regime. "Nothing happens" is the symptom of BOTH too close
  (latched) and too far (weak); the owner can't tell them apart.

### F-d. Relay yoke orientation matters (calc, misc.json)
L-bracket yoke's upright edge under the +y half (instead of across the hinge line):
core top -5 mm: state 0 flips (+28 uN.m at rest), state 180 does not (-25). At -7 mm: +46 / +31.
=> README should say which way to turn the relay: bracket edge across the hinge line (parallel to the end walls).

### F-e. Test 2 washer latch is far stronger than any coil can flip (calc)
Latch torque at rest with steel taped under the 1 mm skin: 10 mm washer -3238, 6 mm -1144, 12 mm -3926 uN.m
(relay core at 1 mm: -1186; relay can drive about +-470 at 93 A-t). So test 2 shows snap/no-rock behaviour, but
"how firmly it holds" says nothing about a coil-flippable latch; size of the washer changes it 3x.

### F-f. Test 1 (hand cube) will work robustly (calc)
Hand cube 10 mm under the plate top: +-1142 uN.m at rest, stays same sign through the whole swing (304 at 90 deg),
and holds the flap at the far side. At 15.5 mm: +-364 (still > gravity 100-140). Verified sound.
BUT: hand cube pulls the flap's cube along its tunnel (lateral forces ~0.1 N vs 9 mN weight); with the 9 mm slack (F-a)
the cube migrates toward the mouth in about half of the hand positions. F-a affects all three tests.

### F-g. Real size, first cut: 3x1 N35 disc, 1 mH CD54 at 0.79 A does NOT start (calc, real_base.json)
Geometry: 15 mm pitch, flap 2.6 thick (1.4 tunnel + 2x0.6 skins), hinge 1.3 above base top, disc centre 3.1 from the
hinge (bore r 0.625 + 0.8 wall + 1.65), CD54 top 0.9 below base top (0.6 skin + 0.3 for the +-0.35 height tolerance).
tau_theta (uN.m), + lifts:
| theta | 0 | 5 | 10 | 20 | 30 | 45 | 60 | 90 | 120 | 150 | 170 | 180 |
| latch | -69 | -46 | -31 | -15 | -8 | -3 | -1.5 | 0 | +1.5 | +8 | +31 | +69 |
| coil on 0.79 A | -12.5 | -0.3 | +6 | +11 | +11 | +9 | +8 | +7 | +11 | +25 | +60 | +107 |
| on, nbrs = start colour | -12.3 | +0.9 | +8 | +14 | +16 | +15 | +13 | +12 | ... | +109 |
| on, nbrs = target colour | -14.0 | -5.5 | ...
Coil term at rest ~+56 vs latch 69 -> pressed down. Mid-swing drive is healthy (+7..16, unlike the rotor's ~0),
end pull is strong. So it is a START problem only. Neighbours change the rest torque by only ~1.5 uN.m.

### F-h. Print: interleaved colour changes on the flap plate (geometry)
flap_prototype.3mf puts the cell (black walls up to 12.8 mm, white inlay at 2.55-3.0 mm) on the same plate as the two
flaps (colour split at 3.35 mm, white above). From 3.35 to 6.7 mm the flaps need white while the walls need black:
~22 layers x 2 colours + 3 inlay layers => ~25 AMS swaps (black->white purges are the expensive ones), vs ~4 if the
flaps print on their own plate. Fix: separate plates/objects (or a separate 3MF) for the cell and the flaps.

### F-i. Plate skin is a 26 mm bridge (geometry)
The 26x26 underside recess prints open to the bed, so the 1.0 mm skin above it is a 26 mm bridge. P2S can do it, but
the underside will sag/string (the relay/washer face). Not serious; could print the cell upside down? (no: walls).

### F-g2. Real-size forces at rest (calc, t_real_force.py; CD54 top 0.9 below base top, disc 3.1 from hinge)
| disc | A-t | tau(0) | tau(10deg) | F (y toward hinge, z) mN |
| 3x1 | 0 (latch) | -68.9 | -31.2 | 9.2, -21.9 |
| 3x1 | 212 (1 mH 0.79 A) | -12.5 | +6.1 | -4.9, -11.3 (still pulled DOWN) |
| 3x1 | 313 (470 uH 1.7 A) | -0.4 | +14.2 | -7.9, -8.9 (still down) |
| 2x1 | 0 (latch) | -18.4 | -7.4 | 2.5, -5.6 |
| 2x1 | 212 | +7.1 | +9.1 | -3.8, -1.0 |
| 2x1 | 313 | +12.7 | +12.8 | -5.2, 0.0 |
Latch torque is almost all vertical pull x 3.1 mm lever; the coil's start help is ~half the orientation torque from the
flange rim's radial field. With 3x1 the coil can't reverse the net vertical pull at either coil value.
Bore friction is small: 0.35 x 9 mN x 0.5 mm = 1.6 uN.m.

### F-g3. Real-size start torque vs coil depth and disc offset (calc, real_start.log; single CD54, no neighbours)
3x1 disc, tau(0) with coil on (1 mH 0.79 A / 470 uH 1.7 A), latch in brackets:
| coil top below base top | delta 2.2 | delta 3.1 | delta 4.5 |
| 0.6 | -37 / -21 (latch 113) | -44 / -29 (109) | -8 / -4 (30) |
| 0.9 | -6 / +8 (69) | -13 / -0.5 (69) | -1 / +4 (23) |
| 1.2 | +10 / +21 (43) | +4 / +14 (45) | +4 / +9 (18) |
| 1.6 | +18 / +27 (24) | +14 / +23 (26) | +9 / +13 (13) |
=> For the flap the coil must sit FARTHER away than the rotor's 0.6 mm: ~1.2-1.6 mm below the base top
(disc bottom ~2.0-2.4 mm above the coil top). Closer is worse, because the latch grows faster than the push.
Smaller offset (2.2, rod-retained disc) is a little better than 3.1. CD54 height tol +-0.35 => design nominal
at >= 1.5 so the tallest coil still sits >= 1.15 below.
Demo (relay_delta.log): cube farther out helps a bit (delta 7.5: +37 at core 3 mm down, +54 at 5 mm) but never
beats flat-table gravity (100-140); not worth changing.

### F-j. End-face friction in the wall test (calc, estimate)
Hinge upright: the whole flap (2.2-3.1 g) rests its end face on the lower end wall. Flat face on flat wall,
mu 0.3-0.4, mean radius ~6.3 mm => ~50-60 uN.m friction torque; the relay's best start torque is ~+40.
Fix: a ring boss on each end wall's inner face around the axle hole, OD 3.0, 0.4 proud (contact r <= 1.5) => ~10 uN.m.
Keep 0.4 mm flap-to-boss (END_GAP), so 0.8 to the rest of the wall; the wall still blocks the tunnel mouth.
Same idea at real size (fins with small thrust bosses): flap 0.33 g => ~1 uN.m vs ~4 with full end-face contact.

### F-k. White inlay is 0.45 mm (3 layers) of white over black (opinion, print experience)
White PLA that thin over black reads grey; the flap's white half is 3.35 mm thick and will read whiter, so the
"whole cell white" state shows two whites. The inlay can go to 0.9-1.0 mm (it sits inside the recess footprint, the
skin there is 1.0). Real size: base white stripe >= 0.8 mm, which matches the deeper coil gap the sim wants.

### F-l. Stand on its side: the cell isn't held (geometry)
Pocket engages the 3 mm plate by only 1.5 mm (stand top 26.5, ledge 25, plate top 28); cell's walls/flap stick out 13 mm,
nothing holds it outward. In test 2/3 on its side it tips out, and the hand-held relay pushes it out. README doesn't say
to tape it. Fix: say "tape the plate to the stand on two sides before turning it", or deepen the pocket.

### F-m. Neighbour coil firing (calc, t_xtalk_coil.py; 3x1, coil top 1.6 down)
Neighbour across the hinge (15 mm, our disc 11.9 mm from it) firing at 0.79 A changes our holding torque by up to
4.2 uN.m against a 26 uN.m latch; along the column 0.55. Safe.

### F-c2. Demo relay dynamics, wall position (calc, t_demo_dyn.py; relay L/R 3 ms assumed)
Core top 5 mm below the plate top (4 mm below the recess ceiling): rest torque coil-on +28, mid-swing +41..49.
J 0.86-1.27e-7. Pulse >= 100 ms flips (lands at 130-190 ms) when the end friction is <= 15 uN.m; with 30-50 uN.m
(the flat end face, F-j) it never starts. So the thrust boss decides whether test 3 can pass at all.

### F-n. Real-size disc retention: rod-retained slot works (CadQuery, geom_slot.py)
Flap 2.6 x 7.0 x 13.4, bore 1.25 on a 1.0 rod. Slot 3.3 x 1.4 from the knuckle face, through the bore line, to a round
end at 2.2 mm from the hinge. One valid solid; the 3x1 disc slides in from the knuckle side; the rod then passes and
blocks it (0.2 mm play). Knuckle still bears on 10.1 of 13.4 mm. No tall fins needed (the end-face tunnel of the demo
would need fins ~5 mm tall above the base between every pair of dots to cover the mouth at all angles).
And delta 2.2 is slightly better for the start torque than 3.1 (F-g3).
Core 6-7 mm below the plate top: rest +42..45, flips with friction <= 30 at a 0.5 s touch (lands 125-270 ms);
50 never. Window for test 3: core 5-7 mm below the plate top = 4-6 mm of spacers between relay top and recess ceiling.

### F-o. Real size, 3x1, coil top 1.6 below base top, delta 3.1, 1 mH 0.79 A, with neighbours (calc + dyn.py)
| theta | 0 | 5 | 10 | 20 | 30 | 45 | 60 | 90 | 120 | 150 | 170 | 180 |
| latch | -26 | -18 | -13 | -7 | -4 | -2 | -1 | 0 | ... | +26 |
| on, no nbrs | +14 | +15 | +15 | +13 | +11 | +9 | +7 | +6 | +8 | +17 | +36 | +58 |
| on, nbrs show start colour | +15 | +16 | +17 | +17 | +16 | +14 | +12 | +11 | ... | +58 |
| on, nbrs show TARGET colour | +13 | +10 | +7 | +1 | -2 | -2 | -0.4 | +1 | +3 | +13 | +34 | +57 |
Dynamics (J 5.2e-9, friction 2 uN.m, e 0.3): free flip needs >= 24 ms (lands at 62-84 ms); helped >= 12 ms;
HARD case (all 8 neighbours already show the target colour) never flips up to 40 ms: it stalls at 30-60 deg where the
neighbours' drag (~9-10 uN.m) cancels the coil. Same verdict as decision 39 for the rotor: 3x1 on 1 mH fails the hard flip.
Energy check: gain 0-20 deg ~2.4 uJ vs loss 20-90 ~0.7 uJ (no friction) / ~3.2 uJ (2 uN.m friction) -> friction-limited.

### F-p. Mid-swing stall: a too-short pulse leaves the flap standing (calc, dyn.py, 3x1 gap 1.6 free case)
With the coil off, the latch alone is ~0 between ~45 and ~135 deg (+-4 uN.m at most), so pivot friction holds a flap
that the pulse didn't carry far enough: friction 1 uN.m -> 16 ms pulse stops at 124 deg; 2 uN.m -> 16 ms stops at 57,
20 ms at 162; 3 uN.m -> 16/20/24 ms stop at 38/81/156 deg. A hinge-upright flap is a door: no gravity to finish the
job. Visible failure (a dot standing out ~8 mm). The pulse must last until the flap is past ~150 deg (60-70 % of the
flip time), i.e. calibrate on "lands", not "moves", and keep pivot friction low (thrust bosses, smooth rod).
Landing 56-92 rad/s; e 0.3 -> rebound ~3-6 deg, then latched. Bounce is harmless.

### F-q. Real size: shortest pulse that lands (dyn.py, J 5.2e-9, e 0.3; f = pivot friction)
| config (1 mH, 0.79 A) | free | nbrs help | HARD (nbrs show target) |
| 3x1, delta 3.1, coil 1.6 down | 20 ms (f1) / 24 (f2) | 12 | never, up to 100 ms (mid-swing net < 0) |
| 3x1, delta 2.2, coil 1.2 down | 24 | 16-20 | 40 ms (f1) / 50 ms (f2) -> over the firmware's 40 ms clamp |
3x1_d2.2_gap1.2 tables: latch -43 at rest; on: +10 (0) / +16 (20) / +12 (90) / +79 (180); hard case on: +8.5/+9.7/+5.4.
Flips land 50-75 ms after the pulse starts (the flap is slower than its tiny inertia suggests: mid-swing drive is only
~5-12 uN.m because the magnet passes over the coil axis at 3 mm with its moment horizontal).

## DRAFT RANKING (to finalise after runs A/B)
1 demo test 3 relay (F-c, F-c2) | 2 real coil depth + magnet choice (F-g..F-g3, F-o, F-q, A/B) | 3 cube slides (F-a)
4 real mid-swing stall / long pulse (F-p, F-q) | 5 end friction + thrust bosses (F-j) | 6 real disc retention (F-n)
7 stand on its side (F-l) | 8 relay bracket orientation (F-d) | 9 test 2 framing (F-e) | 10 CD54 height tol
11 non-magnetic rod | 12 print: colour swaps, inlay, bridge, recess | 13 look (opinions)
Sound: test 1 (F-f), build-script checks + check_print ok, rules 1-4, neighbours at rest (+-1.5), coil crosstalk (F-m),
colour logic, single magnet = no polarity mistakes, upright hinge = no gravity torque.

### F-r. Candidate A: 2x1 N35, delta 2.2 (rod-retained), CD54 1 mH top 1.6 below base top, 0.79 A (calc)
latch: -6.0 (0) ... 0 (90) ... +6.0 (180). Coil on, hard case: +12.6 / +8.3 (20) / +4.7 (45) / +3.2 (90) / +9.1 (150) / +22 (180):
positive all the way in every neighbour case.
Shortest pulse that lands: free 20-24 ms (f 1-2 uN.m), helped 12-20, HARD 32-40 (f1) / 40-50 (f2); lands 70-110 ms.
Shorter pulses leave it standing at 26-131 deg. Hard case sits at/over the firmware's 40 ms clamp (decision 38).
Holding is weak: 6 uN.m at rest (rotor 2x1 had 17 on 5x the inertia), ~0 from 45 to 135 deg.

### F-s. Candidate B: 3x1 N35, delta 2.2, CD54 470 uH (184 t, 1.7 A = 313 A-t), top 1.6 below base top (calc)
latch -24 at rest. Coil on, hard case: +25.8 / +16.1 (20) / +8.2 (45) / +6.4 (90) / +24 (150) / +63 (180).
Shortest pulse that lands: free 12 ms, helped 12, HARD 24 ms (lands 49-122 ms). Best margins of the set.
=> The flap does not escape the coil-strength question: 3x1 on 1 mH is marginal/fails the hard case (like the rotor,
decision 39); 2x1 on 1 mH (A) works with 32-50 ms hard-case pulses and a weak 6 uN.m hold; 3x1 on 470 uH (B) works
with 24-32 ms and 24 uN.m hold. All of them need the coil ~1.5-1.6 mm below the base top, not 0.6.

## FINAL (report as handed back)
Ranking: 1 test 3 relay is latch-dominated (demo) | 2 real-size coil depth + magnet/coil (real) | 3 cube slides 9 mm (demo)
| 4 slow flip / mid-swing stall, long pulses (real) | 5 end-face friction -> thrust bosses (both) | 6 disc retention at
real size -> rod-retained slot (real) | 7 stand on its side drops the cell (demo) | 8 relay bracket orientation (demo)
| 9 test 2 washer latch 10-40x too strong to mean anything about holding (demo) | 10 CD54 height tolerance (real)
| 11 rod must be non-magnetic (real) | 12 print: ~25 AMS swaps, 0.45 inlay, 26 mm bridge, recess size (demo)
| 13 look: 2.6 mm step, edge stripe, fin ticks, 8.5 mm swing, top vs PEI texture (real, opinion).
Scripts: flap_work/flapsim.py (+ t_*.py, dyn.py, geom*.py); results *.json / *.log next to them.
