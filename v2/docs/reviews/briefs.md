# Reviewer briefs (to restart the review)

Five reviewers, one area each. To restart one, give it the shared context, its area,
and this line: "Your earlier run was cut off. Read `v2/docs/reviews/<file>` first: keep
those findings (re-check one only if it's cheap), then carry on with what it hasn't
checked yet."

## Shared context

- Repo: your worktree. First run `git fetch origin claude/diy-flip-dots-display-b0s0an && git checkout --detach FETCH_HEAD`.
  Everything of ours is under `v2/` (entry `v2/README.md`). Don't touch anything outside `v2/`
  (the original author's project).
- Owner: US hobbyist, cost-conscious. Bambu Lab P2S (0.4 mm hardened steel nozzle, 256 mm bed)
  with AMS, soldering iron, multimeter (maybe no calipers, no scope, no bench supply).
  Power: 5 V 10 A barrel supply through a 5 A inline fuse. ESP32-S3 (C6 alternative), Home
  Assistant. Constraints: no hand-wound coils; simple designs when no function is lost; free
  rotor colours; parts shouldn't rely on glue alone. Nothing ordered yet.
- Stages: 0 loose-coil 3x3 rig on a DRV8833 (`v2/plan/stage-0-rig.md`), 1 4x4 JLCPCB board
  (`stage-1-board.md`), 2 16x16 module (`stage-2-module.md`), 3 5x3 wall (`stage-3-wall.md`).
- Pixel: octagonal two-colour rotor (13.8 mm long, 13.4 mm across flats, 15 mm pitch) printed as
  two halves split through the axle; two 3x1 mm N35 discs (same direction) slide into tunnels
  (0.6 mm bridged roof) inside each face skin, 3 mm off-centre over a CD54 1 mH SMD drum coil
  0.6 mm behind the swept circle; 1.0 mm brass axle; arc stop groove on the +x end cap on a
  0.8 mm boss (stops 10 deg past the detents). Halves join by pins + glue or, on trial
  (decision 34), "axle-lock". Rotor 0.75 g + 0.11 g magnets, inertia 2.61e-8 kg m2 with magnets.
  Decisions 1-35: `v2/docs/decision-log.md`; parameters `v2/params.yaml`.
- Code: CAD `v2/mechanical/cad/` (fliphex_cad.py, build.py, check_fit.py, check_print.py),
  exports `v2/mechanical/export/`; electronics generator `v2/electronics/gen/`, boards
  `v2/electronics/pcb/block_4x4/`, `module_16x16/` (fab files in `fab/`); firmware
  `v2/firmware/esphome/` (component `components/fliphex/fhx_*`), tests `v2/firmware/tests`,
  `v2/firmware/tools/check_bitmap.py`; physics/research `v2/research/`; costs `v2/plan/cost-model.md`.
- Lessons from the owner's first prints: regions that started in mid-air (fixed, decision 35);
  leaky 3MF meshes (fixed); a magnet tunnel drawn with 0.15 mm width and 0.1 mm height
  clearance came out too tight (the real 3x1 tunnels still use magnet_fit 0.15 and
  tunnel_clear 0.10: open question).
- Tools: python3 (cadquery, numpy, trimesh, shapely, networkx, rtree), kicad-cli, esphome
  (`esphome config` needs a dummy secrets.yaml: delete it after, never commit), node 22, cmake/g++.

## Rules

- Review only: no commits, pushes or PRs. Experiments in your worktree or /tmp are fine.
- Verify each finding (run, compute, measure) and say how, with your confidence. Don't re-report
  what the decision log settles unless you have new evidence.
- Priority: anything that wastes money, prints or time or stops something working; then
  simplifications; then nice-to-haves.
- Save as you go: keep `v2/docs/reviews/<your file>` inside your worktree up to date (first line
  `Status: in progress`, `Status: done` at the end; a line on what you've checked; each verified
  finding as soon as you have it; a "checked and fine" list). A job copies it out and pushes it.
- Report: a ranked list; each finding: title, severity (blocker / major / minor / improvement /
  simplification), where, what's wrong with the evidence, the concrete fix, its cost. Then
  "checked and fine". Under ~1500 words.

## Areas

### rotor.md: the rotor, printing and assembly
Every rotor feature against real FDM on a P2S at the README settings (0.45 skin, pins 1.2 /
sockets, tunnel walls 0.5, roof 0.6, hub tab 1.0, rings and webs, the visible face as first
layer, undersize holes, bridge sag); recommend clearances for the disc tunnel (width, height),
axle bore (1.25 for a 1.0 rod, printed sideways), pins, axle-lock tab and ring; does the fit
coupon test what the rotor needs. Bench assembly: room in front of each tunnel mouth, the
polarity procedure, closing the halves, threading 16 rotors on a 240 mm rod with the boss
entering the notch. Stop groove across the colour line (a step could catch the boss), end
play. Mass and inertia cuts that don't bring back floating regions. Run check_fit.py and
check_print.py and look for gaps in what they test. Over-complication.

### structure.md: frames, rig base and structure
Frame vs board (bosses vs the .kicad_pcb holes, M3 screws into plastic: hole size and depth vs
screw length, nothing on the board front touching the frame, the 0.6 mm coil gap as a tolerance
stack, axle height). Frame printability (240 mm frame on a 256 mm bed, warping, wall thickness,
axle holes in thin walls, the 0.8 mm stop bosses, half-thickness seam walls). Rig coil base,
shims, coil swapping, holding wired coils down. Wall: joiners, hangers and cleat for ~0.53 kg
per module, seams, back clearance. Fit coupon coverage. Over-complication.

### electronics.md: circuit, boards, JLC files
Both-direction drive through the matrix, diode orientation and sneak paths with several coils
per pulse, inductive kick paths, gate drive levels (74AHCT buffers, P-channel high side),
power-up state, the RC limiter's real cut-off vs the pulse widths, currents for 1 mH / 470 uH /
330 uH and several coils per pulse, part ratings, bulk and decoupling, plane/trace current. Run
`kicad-cli pcb drc` on both boards; connector pinouts vs the electronics README and firmware;
polarity silk; mounting holes. BOM: valid LCSC numbers, footprints, values; CPL rotations;
basic vs extended parts; stock; the `_no_coils` files. Over-complication and cost.

### firmware.md: ESPHome component, configs, tests
Coil on-time bounds in every path (flips, test_pixel, calibration, heat test, resync, boot,
OTA, a crash mid-pulse), current budget, the rig's DRV8833 (no hardware limiter; sleep pin;
parallel channels). Bit order vs the boards (check_bitmap.py), chain order, `rotated` modules,
scheduling, resync, calibration, HA action/entity names used by the stage pages, rig web
buttons. ESP32-S3 / C6 pins (strapping, USB, flash/PSRAM, ADC) vs the wiring docs. Run the unit
tests, `esphome config` on every top-level YAML, compile one if feasible. Over-complication.

### physics-plan.md: physics, plan and docs
Re-check the simulation's conclusions (torque vs detent, hard flip against 8 neighbours,
holding, crosstalk, heating, ~16 ms pulse at 0.8 A) with the current inertia and a magnet up to
~0.3 mm farther from the coil; the R10 claim (2x1 discs fix a failed hard flip). Stage 0 buy
list (right, sufficient, nothing unused). Every stage step and test doable with a multimeter and
the ESP32, measurable pass criteria, named files/entities/buttons exist. Consistency across all
docs and the cost model. Over-complication.
