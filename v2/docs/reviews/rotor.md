Status: done

(Written in the reviewer's worktree: the sandbox would not let this agent write to /home/user/fliphex/v2/docs/reviews/rotor.md in the main checkout.)

Checked so far: ran check_fit.py (passes) and check_print.py (all 24 files pass) at afd3f60; sliced both rotor halves (pins and axle-lock) with PrusaSlicer 2.7.2 set to Bambu Studio's P2S defaults (classic walls, thick bridges off, bridge flow 1.0, 0.2 mm first layer, 0.15 mm layers, elephant-foot compensation 0.15; checked against Bambu Studio's own profile files) and compared every layer's toolpaths with the CAD; worked out inertia and balance from the CAD. Second run (at 609a281): sectioned the exported halves at the slicer's layer midpoints (0.2 first layer, 0.15 layers) around the axle bore; worked the stop groove's path across the colour line and its clearance budget; worked the threading procedure (Stage 0 step 4, Stage 2 step 5) against the geometry. Nothing left to check.

# Rotor review (print and assembly)

## Findings (numbered in the order found; by priority: 1, 6, 3, 5, 8, 2, 4, 7)

Gap in the checkers: check_print.py tests mesh closure and mid-air islands only, and check_fit.py tests rotor-frame interference at nominal size. Neither checks a clearance as sliced: the tunnel height, the split bore, the groove floor and the pin cores. That is how findings 1, 2, 4 and 6 got past them. A layer-midpoint section test, like the one used for finding 6, would catch all four.

### 1. The 3x1 disc will not slide into its tunnel: the slot prints about 0.95 mm tall for a 1.0 mm disc
- **Severity:** blocker (Stage 0 rotor plates)
- **Where:** `v2/params.yaml` `tunnel_clear: 0.10`, `magnet_fit: 0.15`; `fliphex_cad.py:172-189`
- **Evidence:** In the sliced half, the skin's third layer ends at z 0.50, not 0.45, because the first layer is 0.20 mm. The roof's first layer is a bridge from z 1.55 to 1.70. So the slicer leaves a 1.05 mm gap for a 1.0 mm disc. A free-hanging bridge strand that thin (0.42 x 0.15 mm) curls into a round strand about 0.28 mm across, hanging from the nozzle at z 1.70. That puts the roof's underside near z 1.42, before any sag. The roof's first loop across the tunnel mouth is an unsupported overhang perimeter, so the mouth, where the disc goes in first, is the lowest point. This is the same failure as the cube demo: its 0.1 mm clearance also slices to about 0.1 mm. Confidence: high.
- **Fix:** `tunnel_clear: 0.40`. With 0.15 mm layers the slicer rounds the clearance in steps: 0.175-0.325 gives a 1.20 mm slot and 0.325-0.475 gives a 1.35 mm slot. 0.40 sits in the middle of the second step, and I sliced it to confirm a 1.35 mm cavity with the bridge at 1.85-2.00. That leaves roughly 1.15-1.2 mm after the strand curls and sags. Set `magnet_fit: 0.30` too: the tunnel walls are single 0.5 mm lines, the disc is 3.0 mm ±0.05 and plated, and small slots print 0.1-0.15 mm undersize. The play doesn't matter: the coil-side disc is pulled flat against the skin and centred by the core, and the far disc rests against its roof, held there by the other disc's ~1.6 mN pull. Print the halves at 0.15 mm (the steps change with layer height).
- **Cost:** two numbers, rebuild, about 0.003 g more per rotor; nothing else moves.

### 2. The 0.4 mm floor behind the stop groove (and its entry notch) is not printed: the groove becomes a slot through the +x end cap
- **Severity:** minor (it works, but not as drawn)
- **Where:** `params.yaml` `stop_groove_depth: 0.60` with `cap_t: 1.0`; `_cut_axle_and_stop` (`fliphex_cad.py:54-70`)
- **Evidence:** With classic walls and thin-wall detection off (both Bambu defaults), every layer the groove crosses (36 layers in the ON half, 42 in the OFF half, both joins) leaves out the 0.4 mm floor. 0.4 mm is narrower than one 0.42 mm outer line. Arachne or "Detect thin wall" do print it. Without the floor, the boss doesn't bottom out as decision 29 intends. Instead the rotor's +x end face rubs the wall, and each half's +x hub hangs from one quadrant of the cap.
- **Fix:** leave at least 0.5 mm of floor. Either `stop_groove_depth: 0.50` with `stop_boss_h: 0.70` (the boss is then 0.3-0.5 mm into the groove; I sliced this and the floor prints), or `cap_t: 1.1` and keep 0.6/0.8 (+0.04 g, about +3 % inertia).
- **Cost:** a parameter or two; the rotors and frame rebuild.

### 3. `fit_coupon()` doesn't test what the two-piece rotor needs
- **Severity:** major (a wasted print round)
- **Where:** `fliphex_cad.py:439-470`; Stage 0 tests 0.1-0.3
- **Evidence:** The magnet row is vertical blind holes, which is the one-piece rotor's pause pocket. There's no bridged slot and no height clearance, and those caused the demo failure. There's no pin/socket pair. Fin A is a horizontal hole, but in the pins rotor the bore is two open half-grooves on the top surfaces of the halves.
- **Fix:** add a row of 5 mm tunnels exactly like the rotor's (0.45 mm floor, 0.5 mm walls, 0.6 mm bridged roof, open at both ends), at width +0.20/0.30/0.40 and height +0.25/0.40/0.55, plus three Ø1.2 pins and sockets at +0.15/0.25/0.35; print the coupon at 0.15 mm layers.
- **Cost:** about 25 lines; the coupon print gets about 10 minutes longer.

### 4. Pins print as hollow single loops; each socket breaks out through its wedge's slope
- **Severity:** minor
- **Where:** `pin_d 1.2`, `pin_fit 0.15`, socket depth `ph + 0.3` (`fliphex_cad.py:205-210`)
- **Evidence:** The slice shows each Ø1.2 pin as one 0.42 mm loop with a hole about 0.36 mm across in the middle. Probing the CAD shows the Ø1.35 x 1.5 socket breaks through the 45° wedge for x > -4.79, and the pin tip pokes 0.1 mm out. A vertical Ø1.35 hole prints about 1.2-1.25 mm and the pin about 1.2-1.25 mm, so the "glue fit" may have no clearance at all.
- **Fix:** `pin_fit: 0.30`; socket depth `pin_h + 0.1`; optionally `pin_d: 1.5`, which prints solid as two loops.
- **Cost:** parameters.

### 5. The polarity procedure depends on a "marked face" that only the top disc has, and on each bag of magnets being marked the same way
- **Severity:** minor (Stage 0); major for Stages 2-3 (512 discs per module)
- **Where:** `mechanical/README.md` "Magnets into the halves", steps 1-3
- **Evidence:** I checked the logic: ON halves marked face down and OFF halves marked face up does give both discs the same direction, and the step 3 check is consistent. But only the top of the stack is marked. Once a disc is off the stack it can flip unnoticed. A second straw marked "top" may be the opposite pole, and the check, done with a disc from the same straw, passes anyway. The result would be inverted dots that are only found after a 240 mm rod is threaded.
- **Fix:** keep one marked reference disc for the whole project (in a printed holder). Line every new stack up to it before marking. Do the step 3 check with the reference only. Optionally, use the reference under the skin to drag each disc into its tunnel; the disc then takes the reference's orientation.
- **Cost:** wording.

### 6. Pins rotor: the split axle bore slices to about 1.03 mm for a 1.0 mm rod, not 1.25 mm
- **Severity:** major (pins halves bind on the rod; Stage 0 test 0.6 fails and the plates are reprinted)
- **Where:** `axle_clear_rotor: 0.25`; `_cut_axle_and_stop` bore, split by `_split` (`rotor_join: pins` only)
- **Evidence:** I sectioned `export/rotor_half_off.stl` (and the ON half) at the slicer's layer midpoints. Each half is 6.698 mm tall to the split, so its last printed layer ends at 6.65 (the next layer's midpoint, 6.725, is above the part). From the split face down, the half-groove's layers are 1.225, 1.124, 0.92 and 0.50 mm wide, with a floor 0.60 mm down. When the two halves close, the stair corners sit 0.514 mm from the rod's centre at best, so the radial clearance is 0.014 mm, against the 0.125 drawn. Perimeters round off those 0.15 mm steps and slots print undersize, so in practice this is a press fit. The axle-lock halves aren't affected: each of their bores is a whole circle in one half, like coupon fin A. Confidence: high on the geometry, medium on how tight it prints.
- **Fix:** cut the pins-variant bore at Ø1.45 (a separate `axle_clear_split: 0.45`, used only when the bore is split). The same layer calculation then gives 0.155 mm minimum radial clearance at the stair corners. Add a split-bore pair to the coupon (see 3).
- **Cost:** one parameter and a line in `_cut_axle_and_stop`; rebuild.

### 7. Threading: each rotor's -x end hangs 0.4-0.9 mm below the rod line, and the rod meets a flat end cap
- **Severity:** minor (time and frustration: 9 rotors in Stage 0, 256 per module in Stage 2)
- **Where:** Stage 0 step 4, Stage 2 step 5 ("thread a 240 mm rod from the left"); bore ends in `_cut_axle_and_stop`
- **Evidence:** Before the rod goes in, the only thing holding a rotor is the boss at its +x end. The frame lies flat, so the rotor drops until the boss meets the groove's inner wall (3.925 mm). That leaves the rotor's axis 0.175 mm low at +x. Its -x end tilts down until the +x cap's upper edge meets the top of the +x wall (wall front at z = 3). That allows 0.2-0.4 mm of gap over a ~7.4 mm lever, so 1.5-3°, or 0.37-0.75 mm at the -x bore, plus the 0.175 mm. A rod coming from the left only enters a plain Ø1.25 bore if it's within 0.125 mm of centre. So every rotor has to be lifted by hand as the rod reaches it. Confidence: medium (worked by hand, not modelled).
- **Fix:** put a 45° countersink, Ø2.6 at the face, on the outer face of both end caps. It prints, as half-cones on the split face for pins rotors, and its upper half is a 45° overhang. The rod tip then lifts the rotor by itself for offsets up to ~0.8 mm. Add to the steps: "if the rod stops, lift the rotor's left end with a fingertip".
- **Cost:** about 4 CAD lines; +0 g.

### 8. The stop boss crosses the colour seam mid-flip, where its clearance is used up
- **Severity:** minor (a rub or a stalled flip on some rotors)
- **Where:** stop groove (`stop_groove_w: 1.35`, `stop_boss_d: 1.0`); the frame's boss tip
- **Evidence:** The groove spans rotor-local angles 93.8°-266.2°, and the split plane sits at 0°/180°. So every flip carries the boss across the seam at θ = 90°, its fastest point, with no detent there to finish the flip if it slows. Radially, the boss has 0.175 mm a side. The rotor can shift ±0.125 mm on the rod (±0.15 after fix 6), the rod moves ±0.05 mm in the wall hole, and the pins let the halves sit ±0.075 mm apart along the seam (±0.15 at `pin_fit 0.30`). So at the seam the groove wall can step into the boss's path. Axially, once the floor prints (fix 2), the boss's flat tip rides on two floors whose x positions differ by the halves' mismatch. A square-edged tip against a square step has no ramp. No boss position avoids the seam while the rotor goes into the frame face-first.
- **Fix:** `stop_groove_w: 1.60` (0.3 mm a side; the rim, the notch and the axle-lock hub cut still clear, and the stop angles don't change because they come from `stop_boss_d`), plus a 0.25 mm × 45° chamfer on the boss tip in `frame()`, so a step becomes a ramp.
- **Cost:** a parameter and one chamfer; rotors and frame rebuild.

## Checked and fine
- check_fit.py: 0 mm³ from 10° to 170°; contact only at the stops.
- check_print.py: no open edges, no mid-air islands in any of the 24 exports.
- Axle-lock tabs (1.0 mm) and rings print completely in the slice (only the groove floor and the pin cores are missing).
- The tunnel walls (0.5 mm) print as one line; the slot's sliced width is 3.14 mm.
- Elephant-foot compensation (Bambu default 0.15) leaves no lip at the face; the colour line is at the top of the print, so it gets no first-layer lip.
- The space in front of each tunnel mouth (5.2 mm of flat floor, both halves, both joins) is enough for a 3 mm disc.
- Inertia: the skin is 55 % of the plastic's inertia, the end caps 39 % and everything else 6 %. Thinning the -x cap to two lines (0.84 mm) would cut the total by about 2.7 % (1.3 % on the pulse). Not worth it.
- Balance: the centre of mass sits 0.05 mm from the axle with the magnets in, so gravity's torque is 0.4 µN·m against a 67 µN·m detent.
- Assembly orientation: "white face forward" (θ = +10°) puts the entry notch straight back at the boss, so pushing the rotor back seats the boss in the groove. That's consistent with the CAD.
- The rotor doesn't touch the coil while it sits on the boss before the rod goes in: its lowest point is ~0.6 mm above the coil top.
- Axle-lock bores (hub tab and ring) are whole horizontal circles, so the coupon's fin A sizes them.
- End play: the 13.8 mm rotor in a 14.2 mm cell, with the boss 0.4-0.6 mm into the groove at either end; this is unchanged by fixes 2 and 8.
