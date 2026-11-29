Status: in progress

Checked so far: stage pages 0-3, roadmap, cost model (+ costs.yaml, cost_model.py), decision log, research README, mechanical README, electronics README (power, pins, BOM), firmware README, rig_common.yaml / rig_pixel.yaml / fliphex_block4x4.yaml / fliphex_common.yaml / the engine's current budget, the export folder and fab folders against the file names on the pages, sim code (rotor2, dynamics, analyze_flip). Re-derived the stored torque tables' energy margins. Re-ran the torque model (research/sim, unchanged code, OMP 1 thread) for the 3x1 hard case at 0.9 / 1.0 A and for both disc sizes with the magnets 0.3 mm farther from the coil. Ran a fine 1 ms pulse sweep with J = 2.49e-8 (what the sim uses) and 2.61e-8 (the current CAD). Scratch scripts and results: /tmp/claude-0/-home-user-fliphex/3a3a4aaa-71cd-5ca1-8067-2bc64aaea537/scratchpad/sim/ (margin.py, wprof.py, fine.py, runtab.py, tabs.json).

Key physics numbers: hard case (8 neighbours) = the kinetic energy left at the worst point of the swing (frictionless work integral from the 10 deg stop):

| case | A-t | reserve at 130 deg |
|---|---:|---:|
| 3x1, 0.80 A (board at 5 V) | 214 | -0.8 uJ (fails) |
| 3x1, 0.84 A (rig) | 225 | ~+0.3 uJ (coin toss) |
| 3x1, 0.90 A | 241 | +2.0 uJ |
| 3x1, 1.00 A | 268 | +4.9 uJ |
| 3x1, 1.25 A | 335 | +12.0 uJ |
| 3x1, magnets 0.3 mm deeper, 0.80 A | 214 | +1.7 uJ |
| 2x1, 0.80 A | 214 | +10.9 uJ (peak 14.9) |
| 2x1, 0.50 A | 134 | +7.1 uJ |
| 2x1, magnets 0.3 mm deeper, 0.80 A | 214 | about the same as 2x1 |

The threshold for 3x1 is ~0.83 A x 268 = ~222 A-t, not the ~335 A-t the docs give (335 is just the next grid point that passed).

# Findings (ranked)

### 1. R3/R4 never say how to set the 8 neighbours; as assembled (all white) every second flip is the hard case
- Severity: blocker (wrong conclusion from the first flip test)
- Where: v2/plan/stage-0-rig.md:87 (assembly 4, "white face forward"), :129 (R3), :130 (R4); also R8, R9 and R11, which reuse R4. Same gap in stage-1-board.md:98-99 (1.3, 1.4) and firmware/README.md calibration step 1.
- Evidence: the sim's "free flip, ~16 ms at 0.8 A" has no neighbour magnets (study_flip.py case "free"). On the rig all 9 rotors start white. "Centre OFF" is then the easy case, but "Centre ON" flips toward 8 white neighbours, which is exactly the sim's hard case. At the board's 0.79 A it has a reserve of -0.8 uJ (fails at every width), and at the rig's 0.84 A it is a coin toss. Run sweep alternates ON/OFF, so R4 may never reach 40/40, and w0 (and R5's 1.5 x w0) becomes the hard-case width or undefined. The likely conclusion is "the rotor doesn't flip ON", or a reversed magnet or coil, before R5 is ever reached.
- Fix: R3, R4, R9 and R11 (and R8's R4 part) with only the centre rotor threaded (the rod runs through empty cells), which is the case the sim models; add the 8 neighbours for R5-R7. If keeping the left/right rotors in, set them to opposite colours (they cancel by mirror symmetry); top/bottom rows do not cancel that way. On the board (1.3, 1.4), use set_pixel to give each test dot opposite-coloured left/right neighbours and pick dots in the board's top or bottom row, or measure w0 directly in the hard setup (see 5).
- Cost: a few sentences.

### 2. Magnet grade: N52 discs would make the 1 mH hard flip fail clearly
- Severity: major (buying the wrong thing; AliExpress "3x1 mm" listings usually offer N35-N52 and N52 reads as "better")
- Where: stage-0-rig.md:25-26 (buy lines 4-5)
- Evidence: the coil kick scales with the disc's moment M, while the neighbour drag and the detent scale with M^2. N52 (Br ~1.43 T vs 1.2) is +19 % M. From the 0.8 A hard table: coil work to 130 deg = +53.8 uJ, magnetic = -54.6 uJ. With N52 that becomes 64.0 - 77.5 = -13.5 uJ, a clear fail (it would need a 470 uH coil). N35 (or N38) is the right choice, not a cost saving.
- Fix: "choose N35 (N38 also fine); not N42-N52: stronger discs make the hard flip harder". Same note on the 2x1 line and in Stage 2's 512.
- Cost: wording.

### 3. The 3x1 / 1 mH hard flip is a knife-edge, and the rig drives ~6 % more current than the board
- Severity: major (R5 can pass on the rig while 1.5 fails on the board, or pass on one rig and fail on the wall)
- Where: stage-0-rig.md:131 (R5), :136 (R10); stage-1-board.md:89-92
- Evidence: see the table above: the threshold is ~0.83 A, the rig gives 5/(5.5+0.36+~0.1) = 0.84 A, the board 4.55/5.75 = 0.79 A, and 0.70 A at the 4.5 V that R2/1.7 accept, or with a warm coil. The torque model is trusted to +-30 %, so R5 at 0.84 A is ~50/50 and says little about the wall.
- Fix: run R5 (and R10) with a ~1.2 ohm 1-2 W resistor in series with the centre coil (0.84 -> 0.70 A, the board at 4.5 V), and count a pass only that way. Alternative: a firmware "Drive %" (LEDC PWM on the IN pins).
- Cost: one ~$0.20 resistor (add it to the buy list), or ~20 lines of YAML.

### 4. The 330 uH fallback gives no more ampere-turns than 470 uH, and the "~335 A-t needed" is overstated
- Severity: major (simplification: drops a part, a wiring mode and a firmware switch)
- Where: stage-0-rig.md:23 (buy line 2), :131 (R5 parallel-channel wiring); rig_common.yaml:8-9, :76-81, :92-95 (Parallel channels); params.yaml:53-55; research/README.md:72, :168-174, :189; README.md:69; decision-log.md:15 (#7), :19 (#11)
- Evidence: torque depends on N x I. On the same CD54 core, N ~ 268 x sqrt(L / 1 mH) = 184 turns (470 uH) and 154 (330 uH). With the DCRs in fliphex_common.yaml:13 (2.4 / 2.0 ohm):
  - Board: 1 mH 0.79 A = 212 A-t; 470 uH 1.72 A = 316 A-t; 330 uH 2.02 A = 311 A-t.
  - Rig: 225 / 322 / 313 A-t (338 with parallel channels).
  So 330 uH has the same force as 470 uH at +17 % current and energy, with 4 instead of 5 coils per pulse on 10 A, and it needs the parallel-channel wiring. The docs treat the 470/330 currents as if each had 268 turns ("~1.5 A / ~2 A ... supply the missing ampere-turns"). The real requirement in the model is ~222 A-t, so 470 uH has ~40 % margin.
- Fix: fallback order 2x1 -> 470 uH -> stop; drop the 330 uH buy line, the Parallel-channels switch and its wiring text. State the requirement as "~220-230 A-t in the model (+-30 %)", and give each coil's A-t, not its current.
- Cost: doc edits; removes ~15 lines of YAML.

### 5. The width rules: the sweep grid can't resolve 15-20 %, and 1.5 x w0 is not always enough for the hard case
- Severity: major (R9, 1.4 and the R5 width can give wrong answers)
- Where: stage-0-rig.md:130 (R4), :131 (R5 "1.5 x w0"), :135 (R9 "< 20 %"); stage-1-board.md:99 (1.4 "within ~15 %"), :100 (1.5); firmware/README.md calibration 1-2 ("If it fails at 1.5x, the coil value is too high")
- Evidence: the steps 40/30/24/20/16/12/8 ms are 20-33 % apart below 24 ms, so one step already "fails" a 15-20 % criterion. Fine 1 ms sweep (J = 2.61e-8, mu 0.3):

  | case | free | hard |
  |---|---:|---:|
  | 3x1, 0.8 A | 16 ms | fails |
  | 3x1, 1.25 A (~470 uH) | 12 ms | 19 ms |
  | 3x1, 1.8 A | 10 ms | 14 ms |
  | 2x1, 0.8 A | 17 ms | 20 ms |
  | 2x1, 0.5 A | 20 ms | 25 ms |

  hard/free = 1.58 for 3x1 at 1.25 A. The coarse grid happens to round w0 up enough today; with a finer sweep, 1.5 x w0 = 18 ms < 19 ms. The 470 uH coil would then "fail" R5, and the firmware README would say the coil value is too high.
- Fix: 2 ms steps from 24 to 8 ms (the Pulse width number already has step 1). In R5 / 1.5, sweep the width in the hard setup and record w_hard; the working width is ~1.25 x w_hard. Drop the "1.5 x w0" rule.
- Cost: doc edit.

### 6. R11's "calculated ~15-20 K" is ~3x too low for the rig; the test reads as a fail, and with 470 uH it can soften the PLA base
- Severity: major
- Where: stage-0-rig.md:137 (R11); rig_common.yaml:132-142 (heat script, no stop)
- Evidence: 1 mH on the rig: 0.84 A, 16 ms, 4 flips/s = 0.84^2 x 5.5 x 0.016 x 4 = 0.25 W average in the coil. A 6 mm SMD drum is ~200-300 K/W even on a test PCB (makers rate Irms at dT = 40 K, ~0.15 W for this size), and worse on a printed shim in a PLA collar. That gives a steady dT of ~50-90 K, and 5 min (tau ~75 s) reaches ~95 % of it. 15-20 K would need ~70 K/W, and nothing in the repo derives it. At 24 ms (the width left from R5) it is 0.37 W. 470 uH on the rig (1.75 A, 2.4 ohm, ~12 ms) gives ~0.35-0.47 W, i.e. 80-140 K, past PLA's ~60 C. On a board with planes it would be lower, so a rig fail doesn't predict the board.
- Fix: run R11 at the display's realistic worst case (text scroll = a frame every 150 ms, ~2-3 flips/s per dot) and record dT. Don't use 30 K as a pass on the rig (test 1.8 is the real check). Abort if R rises more than 20 % (~50 K). Add a "Stop heat test" button (script.stop: heat). Restate the calc as ~40-90 K at 4/s on the rig.
- Cost: doc edit + 3 lines of YAML.

### 7. The rig's gap isn't corrected for the measured coil height
- Severity: major (R4/R5/R8 run at an unknown gap, and the hard flip is gap-sensitive)
- Where: stage-0-rig.md:78-86 (assembly 1-3), :127 (R1), :55 (shims); mechanical/cad/fliphex_cad.py coil_base (pocket floor 1.0 mm below the PCB plane)
- Evidence: with the 1.0 mm shim the gap is 0.6 + (4.5 - measured height). Sumida gives 4.5 +- 0.35, i.e. 0.25-0.95 mm. R1 measures the height but nothing feeds it back into the shim choice.
- Fix: shim = 1.0 + (4.5 - h) to the nearest 0.2 mm; print the shims after R1 (`build.py --extras` already makes 0.6 and 1.4; R8 then uses +-0.2 from that). Calipers are needed for this (see 9).
- Cost: doc edit.

### 8. A 5 A fuse with supply_amps "10" on the wall
- Severity: major (Stage 3: the fuse blows or runs at its limit under animation)
- Where: stage-3-wall.md:38-42 (mounting 3-4), :50 (3.3 at 8 coils/pulse); electronics/README.md power table "Wall" row and power rules; decision-log.md:36 (#28)
- Evidence: the firmware cap is 0.85 x 10 = 8.5 A per pulse (coil_amps = 4.55/5.75 = 0.79 A, so ~10 coils; Coils per pulse 8 = 6.3 A). Life on the full wall pulses almost back to back (1.5 ms gaps), so the 5 A fuse sees ~6-7.5 A RMS, 120-150 % of its rating.
- Fix: rule "supply_amps = the smaller of the supply and the fuse rating". For the wall, either a 10 A fuse (fine for 16 AWG) or supply_amps "5".
- Cost: a $1 fuse or one YAML value.

### 9. Stage 0 buy list: missing items, and a price that leaves out shipping
- Severity: minor (buy too little / cost surprise)
- Where: stage-0-rig.md:1 ("about $40"), :16 ("the totals are in cost-model.md"), :22-35; roadmap.md:10
- Evidence: the listed items sum to $39.80, but LCSC shipping is $8-20 (the page says so), duties extra, and calipers are listed as "probably owned" while R1 and finding 7 need them. Steps 2-3 and section 5 also need hookup wire (coil leads, supply to driver), a small breadboard or perfboard for the divider, cap and fuse junction, and tape; none are listed. The 1000 uF "10-16 V, any" differs from Stage 1's required 10 V / 8 mm / 3.5 mm pitch part. cost-model.md has no Stage 0 or Stage 1 totals.
- Fix: list calipers (~$15), 22-26 AWG hookup wire and a mini breadboard (~$8 together), and the ~1.2 ohm resistor from 3. Buy 4 x 1000 uF 10 V 8 mm/3.5 mm once (rig + 3 boards) and Stage 1's headers and terminals in the same order. Say "$40 of parts + $8-20 LCSC shipping (+ calipers)". Remove the cost-model pointer or add Stage 0/1 lines.
- Cost: doc edit.

### 10. Cost model: the first-module line prices 1 PCB and 1 assembled board
- Severity: minor (the Stage 2 cash outlay is understated)
- Where: plan/cost_model.py:31-38, :55; cost-model.md:33; stage-2-module.md:8 ("1-5 boards"); README.md:32
- Evidence: module_total(1) charges board_per_module ($10 x 1.35) once. JLCPCB makes at least 5 PCBs, and economic PCBA's minimum is 2 boards (Stage 1 already orders "assemble 2"; unverified, LCSC/JLC are blocked from this session). At the model's own prices, Stage 2 is ~$165-200 (2 assembled boards; the second is the next module), not $109. It also adds the $5 barrel adapter and fuse already bought in Stage 0. Wall totals are unaffected.
- Fix: a "first order" line for 5 PCBs + 2 assembled boards; drop the duplicate $5.
- Cost: ~5 lines of Python.

### 11. Tunnel clearance: the coupon doesn't test it, and test 0.3 maps only to magnet_fit
- Severity: minor (improvement; the physics is fine with a looser tunnel)
- Where: stage-0-rig.md:67 (0.3); params.yaml tunnel_clear; fliphex_cad.py fit_coupon (round bores only)
- Evidence: the slot is 1.10 mm under a 3.2 mm bridge at 0.15 mm layers. Bridge sag of ~0.1 mm plus disc tolerance (~+-0.05) can make it too tight, as the cube demo did. Sim with the magnets 0.3 mm deeper: the hard flip gets easier (reserve -0.8 -> +1.7 uJ at 0.8 A), because the detent drops more than the kick. Holding at rest is unchanged, because the ferrite pulls the near disc out against the skin.
- Fix: test 0.3 maps to magnet_fit (width) and tunnel_clear (height); consider 0.20-0.25 as the default; optionally add a tunnel row (clear 0.1/0.2/0.3) to the coupon.
- Cost: doc edit; optional CAD change.

### 12. Hard-flip counting is ambiguous ("20x each way")
- Severity: minor
- Where: stage-0-rig.md:131 (R5); stage-1-board.md:100 (1.5), :107 (1.12, "60/60 each")
- Evidence: with the neighbours fixed, only the flip toward the neighbours' colour is hard; the flip back is the easy case. So "40/40" is really 20 hard flips. 1.12 cycles OFF/ON on 3 dots: 20 hard flips each, so "60/60 each" doesn't add up.
- Fix: "count the 20 flips toward the neighbours' colour; then set the neighbours to the other colour and repeat (20 + 20)"; 1.12: "20/20 per dot".
- Cost: wording.

### 13. Stage 1's 1.4/1.5 need ~640 manual test_pixel calls
- Severity: simplification
- Where: stage-1-board.md:99-100; firmware/README.md calibration step 1
- Evidence: 4 dots x 7 widths x 20 flips = 560 calls, plus 80 for 1.5, each an HA Developer-tools action (test_pixel pulses once per call; fliphex_display.cpp:302).
- Fix: either a `count` parameter on test_pixel (alternating, 600 ms apart, like the rig's sweep) or, for 1.4, scene `checker` at each Pulse width for 1 min (every dot flips every 3 s).
- Cost: ~10 lines of YAML/C++, or a doc change.

### 14. Test 0.6 and the halves check expect things that can't happen without coils
- Severity: minor (false fail)
- Where: stage-0-rig.md:70 (0.6, "settles at a stop in both positions"); mechanical/README.md:140-141 ("The two magnets should pull the halves together")
- Evidence: without coils there is no ferrite detent, so a balanced rotor stops wherever friction leaves it. Two 3x1 N35 discs 11.5 mm apart attract with 3 mu0 m^2 / (2 pi r^4) = 1.6 mN, under half the OFF half's weight (~3.6 mN), which can't be felt by hand.
- Fix: 0.6 passes if the rotor "swings stop to stop without rubbing"; delete the halves-pull sentence (test 0.5 already covers polarity).
- Cost: wording.

### 15. No way to check a coil's actual current
- Severity: improvement
- Where: stage-0-rig.md R2-R5; rig_common.yaml
- Evidence: every "0.8 A / 0.84 A" on the pages is inferred; a DMM can't read a 16 ms pulse.
- Fix: a "Hold centre 2 s" button (2 s at 0.84 A heats a 1 mH coil ~25 K once) read on the 10 A range. It verifies the driver, fuse and leads, and lets the owner size the resistor in 3.
- Cost: 3 lines of YAML.

### 16. Stale or inconsistent numbers
- Severity: minor
- Where / evidence:
  - research/README.md:105 (inertia "2.1e-8 + discs") and analyze_flip.py J_PLASTIC 2.14e-8, vs ~2.26e-8 plastic now (2.61e-8 with discs). Effect <= 1 ms, see checked list.
  - research/README.md:193 and costs.yaml:13 "rotor 0.64 g" (now 0.75 g).
  - research/README.md:119-120, :191: "coil-to-neighbour crosstalk < 10 uN m" is from study_crosstalk.py, which models the old 12 mm bar (rotor.py), not the discs. My estimate for 3x1 discs is ~1 uN m (neighbour drum dipole ~5e-3 A m2 at 15 mm, 0.15 mT on a 6.8e-3 A m2 disc), so fine, but the cited study is the wrong one.
  - electronics/README.md:67 "~1.5 A (470 uH)" vs 2.4 ohm in fliphex_common.yaml -> 1.72 A on the board, ~1.75 A on the rig.
  - stage-1-board.md:91 "~0.75 A" vs params.yaml drive.coil_current_a 0.79 (whose comment formula gives 0.757).
  - mechanical/README.md:17 "26 files" (25 parts + build_info.json) vs decision 32's "24".
- Fix: refresh the numbers.
- Cost: minutes.

### 17. Small step gaps
- Severity: minor
- 18 AWG copper from a spool is curved; R9 needs it straightened (clamp one end, stretch ~1 % with pliers), or a bent axle reads as friction.
- R3 doesn't say to set Pulse width to 30 first.
- R10 should also require R7, and say "all nine rotors": a 2x1 centre among 3x1 neighbours keeps the 3x1 kick/drag ratio, so it fails like 3x1.
- R1/R11 with 2-2.4 ohm coils: short the probes and subtract the reading, and clip the leads so the contact doesn't change between readings (30 K = only 0.28 ohm on a 2.4 ohm coil).
- Cost: wording.

(still to add: free-flip width with the magnets 0.3 mm deeper, and 2x1 at 0.7 A)

## Checked and fine
- Every file the stage pages name exists in v2/mechanical/export (25 parts + build_info.json) and in the fab folders (gerbers, BOM/CPL, _no_coils, hand_solder), and build.py produces each of them.
- The entity and action names on the pages exist in the YAML: Supply minimum during last pulse, Run sweep, Both coils ON/OFF, Parallel channels, Crosstalk test, Heat test, Supply minimum (1 s), Limiter test (PULSE high 2 s), Resync all dots, Identify modules, Coils per pulse, Pulse width, the scenes all_on/all_off/checker/life/manual/text, test_pixel/set_pixel, and the log line "Size: 4x4".
- Test numbering 0.1-0.6, R1-R11, 1.1-1.13, 2.1-2.5, 3.1-3.4 (39 tests) agrees across the roadmap, the stage pages and decision 32.
- Inertia: 2.61e-8 vs the sim's 2.49e-8 changes the minimum pulse by <= 1 ms (3x1: 16 ms at 0.8 A, 12 ms at 1.25 A, hard 19 ms at 1.25 A; 2x1: 16-17 ms free, 20 ms hard at 0.8 A). The "~16 ms at 0.8 A" claim holds.
- The R10 claim (2x1 discs fix a failed hard flip on 1 mH) is sound in the model with a wide margin: a reserve of 10.9 uJ of a 14.9 uJ peak at 0.8 A, still +7 uJ at 0.5 A; unchanged with the magnets 0.3 mm deeper. Drag ~ M^2, kick ~ M.
- Holding: the 3x1 barrier from the stop is 27 uJ, 2x1 6.4 uJ. Gravity on a 0.1 mm CoM offset is 0.84 uN m, and a 0.3 mm magnet shift moves the CoM ~0.02 mm. A tap's linear acceleration gives nJ-level energy on a balanced rotor, so R6 is the right final check.
- Crosstalk from neighbour magnets (+22 / +4 uN m vs a 67 / 17 detent) is consistent across docs.
- Test 1.1/1.8, measuring coil R in-circuit with power off: the diodes and FET body diodes leave no sneak path at multimeter voltages.
- Firmware current budget: (5 - 0.45)/(R + 0.25) x coils <= 0.85 x supply_amps, matching "about 10 with 1 mH, 4 with 330 uH".
- Screw counts: rig 3 x M3x6; 4x4 3 holes per board (9 for 3 boards); 16x16 9 holes.
- Cost model totals match the pages: $109 first module, $63-69 per wall module, ~$0.25/dot (cost_model.py re-run, no diff).
