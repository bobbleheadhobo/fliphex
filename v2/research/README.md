# Research: which pixel to build

**Recommendation:** an octagonal two-colour **rotor** (a short hollow barrel, 14.5 mm
across, on a 15 mm grid) with **two thin disc magnets** in its front and back faces,
flipped by **one off-the-shelf SMD drum inductor** (CD54 class) standing on the PCB
directly behind it. No pins, no hand-wound coils, magnets hidden, coil board
assembled by the factory.

Everything in this folder that is a number is either **[calc]** (computed here, with
the assumptions listed) or **[measure]** (only a prototype can tell). Nothing in
this folder has been tested on hardware.

- [The options](#1-the-options)
- [Why the rotor wins](#2-comparison-and-recommendation)
- [What the simulation says](#3-simulation)
- [Calculated vs must-measure](#4-calculated-vs-must-measure)
- [Files](#5-files)

## 1. The options

A flip pixel needs four things: a **visible element** that shows two colours, a
**bearing**, a **latch** that holds it unpowered, and an **actuator** that flips it.
Hand-winding is excluded, so the actuator must be a part you can buy or print.

| # | Concept | Actuator | Latch | Pitch it can reach | Parts / pixel (approx.) | Verdict |
|---|---|---|---|---|---|---|
| A | **Rotor barrel + SMD drum inductor behind it** (this design) | CD54 drum inductor, upright on the PCB | dot magnet attracted to the drum's ferrite (bistable), end stops preload it | 13-15 mm (coil is 5.8 mm) | coil $0.03, 2 diodes $0.026, 2 discs $0.036, ~1 g PLA | **chosen** |
| B | Flat dot, radial drum lying flat behind, two L-shaped iron pins to the dot edges (earlier chat) | 8x10 mm radial drum + 2 bent pins | dot magnets attracted to pin tips | 19-22 mm | coil $0.05, 2 pins, 2 magnets, 2 diodes | rejected: see below |
| F | Flat dot, one straight iron pin on an upright SMD drum, pin tip in the row gap | CD54 + 1 pin | magnet pole attracted to the pin tip | ~13 mm | coil, pin, rod magnet, 2 diodes | rejected: weak torque, pin per pixel |
| D | PCB spiral coil (original Fliphex Rev3) | copper on a 4-6 layer PCB | magnet on PCB / none | any | "free" coil, 4-6 layer board | rejected: tens of ampere-turns at most |
| D2 | PCB spiral + soft-iron rivet core | PCB coil + nail | iron detent | ~12 mm | cheap, but 4+ layers and hand-placed iron | rejected: still ~10x short of MMF |
| E | Custom U-core coils ordered from a coil factory | wound U-core (commercial style) | core remanence | 10-16 mm | ~$0.05-0.10 at MOQ 1-5k + tooling | not "off the shelf"; worth a quote later |
| G | Scanning flipper: one moving magnet/head on a gantry flips passive dots | 1 actuator for all | passive detent | any | ~$0.02/pixel + ~$40 gantry | rejected: seconds to minutes per frame, noisy |
| H | Servo / solenoid per pixel | hobby servo | gears | 25+ mm | $1-3 | far too expensive |

Notes behind the table:

- **D, PCB coils.** A 20-turn spiral at 0.5 A gives ~10 ampere-turns (A·t). With a
  fixed board area, more turns means thinner, longer copper, so at a fixed voltage the
  ampere-turns barely change. That matches the original author's finding. Our
  simulation says a 15 mm rotor needs roughly 200-340 A·t. A drum inductor packs
  ~270 turns of fine wire on a ferrite core for $0.03.
- **B, the earlier-chat idea.** The simulated detent with pins at the dot edges is very
  strong (140 µN·m), and at 0.3 A (270 A·t) the coil could not overcome it. Worse, with
  the drum behind the dot, the magnet locks onto the drum when the dot is edge-on:
  the simulation shows a **third stable state at 90°**. The pins between rows sit
  2-3 mm from the neighbour's magnet. The concept also needs 2 bent pins and a
  hand-soldered through-hole coil per pixel, and only reaches 19-22 mm pitch.
- **F, single pin.** Fixes the pin count (one per pixel) and uses SMD coils, but the
  torque at the rest position stayed below ~10 µN·m even at 1.5 A in the simulation,
  and a flat dot also needs a free gap between rows for the pin.
- **G, scanning flipper.** The cheapest per pixel, but a 1.2 m wall would refresh in
  minutes. That fails "animations".

## 2. Comparison and recommendation

The rotor fixes the core geometric problem of flat dots: **a flat dot's magnet can
only sit in the plane of the dot, so the iron has to reach into the gap between
dots**, which is where the neighbour's magnet is. A barrel can hide magnets
anywhere inside its own swept circle. So it puts one face of a magnet **right in
front of its own coil, 1.6 mm away**, and a matching magnet at the opposite face for
the other colour. The rotor sweeps only its own outline, so rows sit 0.5 mm apart.

| | Rotor (A) | Flat dot + pins (B) |
|---|---|---|
| Fill factor (dot area / cell) | **81 %** (13.6 x 13.4 in 15 x 15) | ~75 % (18 mm disc in ~20 mm) |
| Coil | SMD, factory placed | through-hole, lying flat, hand soldered |
| Extra metal per pixel | 2 discs | 2 magnets + 2 bent pins |
| False stable states | none in simulation | 90° state found |
| Neighbour coupling | small with disc magnets (below) | pins 2-3 mm from neighbours |
| Look | octagonal "tile" with a flat front facet | flat disc (classic) |
| Main risk | flipping **against** 8 neighbours needs ~250-270 ampere-turns, more than the 1 mH coil gives at 5 V: Stage 0 tries 2x1 discs, then 470 µH | detent too strong, crosstalk |

### Shape, size and density

- **Octagonal prism.** It prints lying on a facet with no overhang above 45°, so there
  are no supports on a display face. It shows a big flat front facet, and the colour
  split falls on the 45° plane, so one AMS colour swap per plate is enough.
- **15 mm pitch.** Commercial flip-dot discs are 13.5 mm (AlfaZeta) and 10/15 mm
  (BUSE, 10.16/15.24 mm pitch). 15 mm gives a commercial look, makes a 16 x 16 module
  exactly 240 mm (fits the P2S's 256 mm bed), and tiles 5 x 3 modules into
  **1.20 x 0.72 m = 80 x 48 = 3,840 dots**. A 13 mm pitch would cost ~33 % more for
  the same wall. The simulated flip time is the same for 12 mm and 14.5 mm rotors.
- **Hexagonal dots** pack well as flat discs, but a hex dot rotating about a vertex
  axis cannot keep its bearings out of its neighbours' swept volumes. Square
  cells also suit text, images and Game of Life.

## 3. Simulation

`sim/` is a small magnetostatics + dynamics toolkit written for this project:

- Magnets and coils use **magpylib** analytic fields. The ferrite drum, iron pins and
  neighbour drums are **voxelised soft iron** (0.45 mm cells). Each cell's
  magnetisation follows `M = Ms·tanh(χ₀H/Ms)`, solved by iteration. That covers
  saturation, not hysteresis.
- **Torque** on the rotor comes from the force and torque on its magnets, cut into
  small dipoles. **Dynamics** integrates `J·θ'' = τ(θ, i(t)) − friction − damping`
  between the end stops (restitution 0.3).
- **Validation** (`sim/validate.py`): a magnet next to an iron plate comes within
  3-5 % of the image method, and the iron sphere within 9 % of 3·H₀. Absolute torques
  are trusted to about ±30 %; ratios more than that.

Assumptions: [assumed] CD54 core geometry (flange Ø5.2, post Ø2.2, 268 turns,
estimated from the 5.5 Ω DCR), [assumed] ferrite µi 500, Bsat 0.32 T, [part] N35
magnets (Br 1.2 T), [calc] rotor inertia 2.31e-8 kg·m² (the two-piece rotor's CAD,
PLA 1.24 g/cm³; decisions 35 and 37) plus discs.

### Findings, in the order they changed the design

1. **The rotor flips with a $0.03 inductor** (`study_rotor.py`, `study_pitch.py`): a
   12-14.5 mm rotor with a long bar magnet flips with 12-24 ms pulses at 0.5-1 A.
2. **Torque at the exact rest position is zero**, so the rotor needs a nudge. Fix: **end
   stops 10° past the magnetic detents**. The detent then presses the rotor against its
   stop (preload) and the coil gets leverage straight away. Rotation alternates
   direction and stays within 160°.
3. **Long bar magnets crosstalk badly** (`study_crosstalk.py`). With 2 x 12 mm bars at
   15 mm pitch, eight parallel neighbours push the centre rotor with up to
   **220 µN·m** at 90°, against a detent of 45 µN·m. A pixel could never flip to
   match its neighbours. Coil-to-neighbour crosstalk was negligible (a neighbour coil
   firing changes the centre torque by < 10 µN·m).
4. **Two thin discs at the faces fix it** (`study_magnets.py`). For the same pole
   strength next to the coil, the dipole moment is ~6x smaller:

   | magnets | detent max (µN·m) | neighbours (all parallel), worst | coil torque at 10° (0.8 A) |
   |---|---:|---:|---:|
   | one bar 2 x 12 mm | 45 | +218 | ~40 |
   | **two discs 3 x 1 mm** | **67** | **+22** | **58** |
   | two discs 4 x 1 mm | 151 | +66 | 100 |
   | two discs 3 x 2 mm | 142 | +77 | 82 |
   | two discs 2 x 1 mm | 17 | +4 | 24 (flip table below) |

5. **The hard case decides the coil current** (`study_flip.py`, `analyze_flip.py`, figure
   below). The coil pushes hard at the start and pulls hard at the end, but does
   almost nothing mid-swing because the discs are far from it. Against eight
   neighbours that already show the target colour, the mid-swing torque is about
   −20 µN·m, so the rotor must coast through on its initial kick.

   ![torque vs angle](figures/torque_vs_angle.png)

   | CD54 1 mH, two 3x1 discs | 0.5 A | 0.8 A | 1.25 A | 1.8 A |
   |---|---|---|---|---|
   | free flip (neighbours neutral) | 20 ms | 16 ms | 12 ms | 10 ms |
   | flip **against** 8 neighbours | no flip | **no flip** | 20 ms | 16 ms |
   | flip with neighbours helping | 20 ms | 16 ms | 12 ms | 10 ms |
   | supply voltage needed for that current | 3.3 V | 5.1 V | 7.6 V | 10.8 V |

   | CD54 1 mH, two **2x1** discs | 0.5 A | 0.8 A | 1.25 A | 1.8 A |
   |---|---|---|---|---|
   | free flip | 20 ms | 16 ms | 12 ms | 10 ms |
   | flip **against** 8 neighbours | 25 ms | **20 ms** | 16 ms | 12-16 ms |
   | flip with neighbours helping | 20 ms | 16 ms | 12 ms | 10 ms |

   (Shortest pulse that flips; axle friction µ = 0.3 on Ø1 mm made almost no difference
   in the model. `results_flip_dynamics.json` lists every case.)

   **The smaller discs flip the hard case at 5 V.** Their kick is weaker (24 vs
   28 µN·m at 10°, 0.8 A), but the eight neighbours drag the swing by only ~4 µN·m
   instead of ~21, so the rotor coasts through. The cost is holding: the detent
   falls from 67 to 17 µN·m. That is still ~20x the gravity torque of a 0.1 mm
   centre-of-mass error (~0.9 µN·m) [calc], but whether it survives knocks can only
   be measured (Stage 0 test R6).

   **A bigger drum doesn't help.** At the same current, a CD75 1 mH kicks weaker than
   the CD54 (43 vs 59 µN·m at 0.8 A; 58 vs 76 at 1.25 A), because its wider flange
   spreads the flux. Its lower resistance (3.5 Ω) gets it only to ~1.16 A at 5 V, which
   is equivalent to a CD54 at ~0.8 A. So the cheap fix stays a lower-inductance CD54.

   **Consequence:** a 5 V supply through the 1 mH / 5.5 Ω CD54 gives only ~0.8 A. The
   design keeps the 5 V single-rail electronics and treats the **coil value as a Stage-0
   decision** (the loose-coil rig). **Corrected by the third review (decision 39):**
   with friction and damping in the dynamic model, the hard flip needs ~250-270
   ampere-turns, not ~335. The 1 mH coil gives ~212 on a board (0.79 A x 268 turns) and
   ~225 on the rig, so 3x1 discs on 1 mH are expected to fail. CD54 470 µH (~1.7 A, ~184
   turns) gives ~316 at 5 V and ~281 at 4.5 V, a 5-25 % margin. 330 µH gives no more
   (~2.0 A x ~154 turns = ~311: turns go with the square root of the inductance), so it
   was dropped. The cheaper lever comes first: **Ø2x1 discs** flip against 8
   neighbours at 0.7-0.8 A in the model (21-23 ms), with a quarter of the holding
   torque and less energy than the 470 µH route; then a smaller coil gap.

6. **Energy and speed** [calc]: 50-150 mJ per flip at 5 V. With 8 coils per pulse
   the simulator flips ~430 dots/s (`firmware/sim`), averaging ~25 W. Game of
   Life on the full wall runs at roughly one generation per 1-2 s, which reads
   like a calm flip-dot animation, not video.

## 4. Calculated vs must-measure

| Quantity | Value used | Status | How it gets measured |
|---|---|---|---|
| CD54 core geometry, turns | 268 turns, flange Ø5.2 | [assumed] | calipers on a sample; DCR with the multimeter (Stage 0 R1). The Sumida drawing gives the flange as Ø5.8 ±0.3; §3.5 shows a wider flange kicks weaker, so the hard-flip margin may be smaller than simulated. Re-run the study with the measured flange |
| CD54 height on the board | 4.5 mm | [part, typ] | calipers (R1). Sumida gives 4.5 ±0.35, which moves the gap between 0.25 and 0.95 mm; the measured height goes into `coil.body_h` before frames are printed |
| Detent holds the rotor | 67 µN·m (2x 3x1 discs, 0.6 mm gap) | [calc] | Stage 0 rig: tap and tilt test (R6) |
| Free flip pulse at 0.8 A | 16 ms | [calc] | Stage 0 rig pulse sweep (R4); checked on the board in Stage 1 |
| Flip against 8 neighbours | needs ~250-270 ampere-turns (dynamic model with friction; decision 39) | [calc] | Stage 0 rig: set the 8 neighbours by hand, find the hard-flip width (R5) |
| 2x1 discs hold and flip at 5 V / 1 mH | detent 17 µN·m; hard flip 21-23 ms at 0.7-0.8 A | [calc] | Stage 0 test R10: 2x1 test plate through tests R5-R7 |
| Coil-to-neighbour crosstalk | ~1 µN·m with disc magnets | [calc] | Stage 0 rig (R7) and the 4x4 board in Stage 1 (1.11) |
| Axle friction (µ, Ø) | µ 0.3, Ø1.0 mm | [assumed] | Stage 0 rig: brass vs copper axle (R9) |
| Rotor mass / inertia | 0.78 g + 0.11 g discs; 2.67e-8 kg·m² with them | [calc] from CAD | kitchen scale (0.01 g) on 10 rotors |
| Ferrite saturation | 0.32 T | [assumed] | indirect: flip-current curve flattens |
| Print tolerances (bores, fits) | 0.15-0.25 mm | [assumed] | `fit_coupon` print (its upright fins print the axle holes sideways, like the real parts) |

## 5. Files

| file | what |
|---|---|
| `sim/magsim.py` | soft-iron + magnet + coil field solver, torque on dipoles |
| `sim/drum.py` | drum-core inductor models (CD54, CD75, 8x10 radial) |
| `sim/rotor.py`, `sim/rotor2.py` | rotor concept (bar magnet / any magnet set) |
| `sim/flatdot.py` | flat dot concepts B and F |
| `sim/dynamics.py`, `sim/analyze_flip.py` | rotor ODE with stops and friction, flip tables |
| `sim/study_*.py` | each study above; `results_*.json` are their outputs; `cache/` holds torque tables |
| `sim/validate.py` | checks against closed-form cases |
| `figures/` | plots used here |

Re-run a study: `cd sim && OMP_NUM_THREADS=1 python3 study_magnets.py` (needs `pip install magpylib scipy`).
