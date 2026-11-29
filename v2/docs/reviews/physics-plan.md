Status: in progress

(Written to the worktree copy: this agent is isolated in its worktree and the tool refused the main-checkout path /home/user/fliphex/v2/docs/reviews/physics-plan.md. Not committed.)

Checked so far: stage pages 0-3, roadmap, cost model + costs.yaml, decision log, research README, mechanical README, electronics README (power, pins), firmware README, rig_common.yaml / rig_pixel.yaml / fliphex_block4x4.yaml / fliphex_common.yaml, export folder vs the file names on the pages, sim code (rotor2, dynamics, analyze_flip). Re-derived the stored torque tables' energy margins; fine pulse sweep (1 ms) with J = 2.49e-8 (sim) and 2.61e-8 (current CAD). Re-running torque tables with the magnets 0.3 mm farther from the coil and at 0.9 / 1.0 A (in progress).

# Physics and plan review (physics + plan/docs)

## Findings (ranked)

### 1. R3/R4 never say how to set the 8 neighbours; as assembled (all white) half the flips are the hard case
- Severity: blocker (wrong conclusion from the first flip test)
- Where: v2/plan/stage-0-rig.md:175 (assembly step 4, "white face forward"), :216 (R3), :218 (R4); also R8, R9, R11, which reuse R4
- Evidence: the sim's "16 ms at 0.8 A" free flip has no neighbour magnets (study_flip.py "free" case). On the rig all 9 rotors go in white face forward. "Centre OFF" is then the easy case, but "Centre ON" flips toward 8 white neighbours, which is the sim's hard case, and that fails at 0.8 A (torque table: the work integral from 10 deg dips to -0.8 uJ at 130 deg; dynamics: no flip at any width). Run sweep alternates ON/OFF, so R4 can never reach 40/40, and w0 (and R5's 1.5 x w0) is undefined. The owner would conclude that the rotor doesn't flip, or blame a magnet or the coil.
- Fix: for R3, R4, R8 (its R4 part), R9 and R11, thread only the centre rotor (the rod runs through empty cells). That is the case the sim models. Add the 8 neighbours for R5-R7. Alternative that keeps more rotors in: left and right neighbours in opposite colours cancel by mirror symmetry, but the top and bottom pair doesn't, so leave those rows empty.
- Cost: a sentence in R3/R4 and in assembly step 4.

### 2. R11's "calculated ~15-20 K" is about 3x too low for the rig, so the test will read as a fail and can soften the PLA base
- Severity: major
- Where: v2/plan/stage-0-rig.md:225 (R11); firmware/esphome/rig_common.yaml:132-142 (heat script)
- Evidence: a 1 mH coil on the DRV8833 draws I ~ 5 / (5.5 + 0.36 + ~0.1) = 0.84 A. At 16 ms and 4 flips/s that is 0.84^2 x 5.5 x 0.016 x 4 = 0.25 W average in the coil. A 6 mm SMD drum runs at ~200-300 K/W even on a test PCB (drum-inductor makers rate Irms at dT = 40 K, ~0.15 W for this size), and worse on a printed shim in a PLA collar. Steady dT is ~50-90 K. With a thermal time constant of ~75 s (~0.3 J/K x 250 K/W), 5 min reaches ~95 % of that. 15-20 K would need ~70 K/W, which isn't plausible, and nothing in the repo derives the figure. At 1.5 x w0 (24 ms, if the width was left at R5's) the coil sees 0.37 W. A 470 uH coil (1.75 A, 2.4 ohm) sees ~0.47 W, which means 100+ K, past PLA's ~60 C softening point. The heat script has no stop button.
- Fix: run R11 at the display's realistic worst case: text scroll draws a frame every 150 ms, so ~2-3 flips/s per dot (Life ~1/s). Record dT, but don't treat > 30 K on the rig as a design fail: the rig cools worse than a board with planes, and test 1.8 is the real check. Abort if R rises more than 20 % (~50 K). Add a "Stop heat test" button (script.stop). Restate the calculated value as ~40-90 K at 4/s on the rig.
- Cost: doc edit + 3 lines of YAML.

### 3. The 330 uH fallback gives no more ampere-turns than 470 uH; "needs 1.25 A" confuses current with ampere-turns
- Severity: major (simplification: drops a part, a wiring mode and a firmware switch)
- Where: v2/plan/stage-0-rig.md:111, :219; v2/params.yaml:53-55; v2/research/README.md:168-174; v2/docs/decision-log.md:19 (#11)
- Evidence: torque depends on N x I. On the same CD54 core, N ~ 268 x sqrt(L / 1 mH) = 184 turns (470 uH) and 154 (330 uH). Using the repo's own DCRs (fliphex_common.yaml:13: 2.4 / 2.0 ohm):
  - Board (0.45 V + 0.25 ohm): 1 mH 0.79 A x 268 = 212 A-t; 470 uH 1.72 A x 184 = 316 A-t; 330 uH 2.02 A x 154 = 311 A-t.
  - Rig: 225 / 322 / 313 A-t (338 with parallel channels).
  So 330 uH gives the same force as 470 uH at +17 % current and energy, 4 instead of 5 coils per pulse, and it needs the Parallel-channels wiring. Neither reaches the "~335 A-t" the docs say is needed. That number is itself an artefact of the current grid: the model fails at 0.8 A by -0.8 uJ and passes at 1.25 A, with nothing computed in between.
- Fix: make the fallback order 2x1 -> 470 uH -> stop. Drop the 330 uH line ($1.60) and the Parallel-channels switch and wiring. State the requirement in ampere-turns. Keep 330 uH only as an alternate if the 470 uH part doesn't fit.
- Cost: doc edits; removes ~15 lines of YAML.

### 4. The 3x1 / 1 mH hard flip is a knife-edge, and the rig drives ~6 % more current than the board
- Severity: major (R5 can pass on the rig while 1.5 fails on the board)
- Where: stage-0-rig.md:219 (R5); stage-1-board.md:91-92
- Evidence: at 0.8 A the hard case misses by 0.8 uJ out of ~30 uJ swings, and the torque model is trusted to +-30 %. R5 at the rig's 0.84 A is therefore a coin toss, while the board gives 0.79 A, and 0.70 A at the 4.5 V the pages accept.
- Fix: run R5 (and R10) with a ~1.2 ohm 1 W resistor in series with the centre coil. That takes 0.84 A down to 0.70 A, the board at 4.5 V. Count a pass only with that margin. Alternative: a firmware drive-% (LEDC PWM on the IN pins).
- Cost: one $0.10 resistor, or ~20 lines of firmware.

### 5. The pulse sweep grid can't resolve the 15 % / 20 % criteria
- Severity: minor
- Where: stage-0-rig.md:218 (R4), :223 (R9 "< 20 %"); stage-1-board.md:99 (1.4 "within ~15 %")
- Evidence: the steps 40/30/24/20/16/12/8 ms are 20-33 % apart below 24 ms, so a one-step difference already reads as a fail. A fine sweep of the sim gives a free flip of 16 ms at 0.8 A for both J values, and 16-17 ms for 2x1.
- Fix: 2 ms steps from 24 down to 8 ms (the Pulse width number already has step 1).
- Cost: doc edit.

### 6. The rig's gap isn't corrected for the measured coil height
- Severity: major (R4/R5/R8 run at an unknown gap)
- Where: stage-0-rig.md:166-171 (assembly 1-3), :215 (R1); mechanical/cad/fliphex_cad.py coil_base (pocket floor 1.0 mm below the PCB plane)
- Evidence: with the 1.0 mm shim the gap is 0.6 + (4.5 - measured height). Sumida gives 4.5 +- 0.35 mm, so the gap is anywhere from 0.25 to 0.95 mm. R1 measures the height, but nothing feeds it back into the shim choice, and the 3x1 hard flip is marginal.
- Fix: shim = 1.0 + (4.5 - h), using the 0.6-1.4 mm shims (`build.py --extras` already makes 0.6 and 1.4). Print the shims after R1.
- Cost: doc edit.

### 7. A 5 A fuse with supply_amps "10" on the wall
- Severity: major (Stage 3: the fuse will blow under animation)
- Where: stage-3-wall.md mounting steps 3-4; electronics/README.md power table "Wall" row and power rules; decision 28
- Evidence: the firmware caps each pulse at 0.85 x supply_amps = 8.5 A (~10 coils x 0.79 A). Life on the full wall pulses back to back (1.5 ms gaps), so ~7-8 A RMS runs through a 5 A fuse.
- Fix: set supply_amps to the lower of the supply and fuse ratings. For the wall, either a 10 A fuse (16 AWG is fine) or supply_amps "5".
- Cost: a $1 fuse or one YAML value.

(more to come)

## Checked and fine
- Every file the stage pages name exists in v2/mechanical/export (25 parts + build_info.json) and in the board fab folders (gerbers, BOM/CPL, _no_coils, hand_solder).
- The entity and action names on the stage pages exist in the YAML: Supply minimum during last pulse, Run sweep, Both coils ON/OFF, Parallel channels, Crosstalk test, Heat test, Supply minimum (1 s), Limiter test (PULSE high 2 s), Resync all dots, Identify modules, Coils per pulse, the scenes all_on/all_off/checker/life/manual, and the actions test_pixel/set_pixel.
- Test numbering (0.1-0.6, R1-R11, 1.1-1.13, 2.1-2.5, 3.1-3.4 = 39 tests) is consistent across the roadmap, the stage pages and decision 32.
- Inertia: 2.61e-8 instead of the sim's 2.49e-8 (2.14e-8 + discs) changes the minimum pulse by <= 1 ms at 1 ms resolution (3x1: 16 ms at 0.8 A, 12 ms at 1.25 A; hard case 19 ms at 1.25 A).
- The 2x1 hard flip at 0.8 A (the R10 claim) has a wide margin in the model: kinetic energy never drops below ~11 uJ of a 14.7 uJ peak, and the neighbour drag is ~3.7 uJ. Drag scales with M^2 and kick with M, so smaller discs always help, provided all 9 rotors are 2x1.
- Screw counts: rig 3 x M3x6; 4x4 board 3 holes each (9 for 3 boards); 16x16 board 9 holes.
- The cost model's totals match the pages: $109 first module, $63-69 per wall module, ~$0.25/dot.
