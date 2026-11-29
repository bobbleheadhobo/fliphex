Status: done
Checked so far: frame bosses vs both PCBs' holes, frame vs every front-side part (sections at 0.05-4 mm above the board), THT tails, parts under the lifted stiffeners, Bambu Studio default wall settings (profile files) and a classic/no-thin-wall slice of the 3x3 frame, rig collars vs frame, screw engagements, Stage 3 hanging and joiners. Second run (from 609a281): coil-gap tolerance stack and axle height, rotor eccentricity vs ribs/bosses/coil (CAD), print orientation and stiffener overhangs, rig shims / coil retention / coil swap, rod ends at seams, PCB outline vs frame at seams, fit coupon coverage.

# Review: frames, rig base and structure (commit afd3f60)

## Findings, ranked

### 1. The 0.4 mm edge walls (and the last column's stop bosses) don't print with Bambu Studio's default settings
- **Severity:** blocker (every frame: 3x3 rig, 4x4, 16x16)
- **Where:** `fliphex_cad.py` frame(), lines 268/271 (`wt / 2` edge walls); `mechanical/README.md` print table (says only "Wall loops 2"); README "Printability ... slice in PrusaSlicer".
- **Evidence:** Bambu Studio's P2S profile chain (`0.20mm Standard @BBL P2S` -> `fdm_process_single_0.20` -> `fdm_process_single_common` -> `fdm_process_common`) sets `wall_generator: classic`, `detect_thin_wall: 0`, outer wall line 0.42 mm, elephant-foot 0.15 (read from the BambuStudio repo). Classic without thin-wall detection insets the outer perimeter by half a line (0.21 mm) per side, so a 0.4 mm strip vanishes. Sliced `frame_test_block_3x3.3mf` in PrusaSlicer with the same settings (classic, no thin walls, 0.42/0.45 lines, 0.2 layers, EFC 0.15): extrusion inside the edge-wall bands is 0 mm at the axle height (z 12.4) and above, and only ~1.6 mm (rib stubs) at z 0.6-1.0 and 5.0; with Arachne the same bands get ~45 mm per layer (the whole wall). The three right-edge stop bosses still print (~3 mm per layer at z 7.4-8.0), but as blobs with no wall under them, i.e. in mid-air. PrusaSlicer's own default is Arachne, which is why the earlier "slices without supports" check passed. On the rig this removes the stop of the right-hand neighbour (the second wired coil's rotor) and the left/right ends of every rod.
- **Fix:** set the wall generator in the file, not in a note: have `mf3.py` write a Bambu `Metadata/model_settings.config` with `wall_generator = arachne` for frame objects (Bambu reads per-object overrides from it), and add "Wall generator: Arachne (needed for the 0.4 mm edge walls)" to the print table as a backstop. Add a check to `check_print.py` that flags any wall thinner than 0.45 mm. Alternative without slicer settings: edge walls 0.45-0.5 mm (seam line 0.9-1.0 mm instead of 0.8).
- **Cost:** ~30 lines (3MF metadata + doc line); no reprint cost if done before the first frame.

### 2. Stage 3 hanging: no bottom standoff, the lower-row cleats have nothing to hook, and the hanger screw has 2.4 mm of thread
- **Severity:** major (Stage 3; wall tilts and loads the top joints)
- **Where:** `plan/stage-3-wall.md` "How the modules join" and "Mounting" steps 1-2; `fliphex_cad.py` hanger() line 353 (`plate=4.0`), STANDOFF/CLEAT_T lines 349-350; `mechanical/README.md` screw list.
- **Evidence:** the hook carries the load 22-34 mm behind the PCB back while the module's mass sits in front of the board. Statics of the hook alone: the bevel and the hook's back face are at most ~14 mm apart vertically, but balancing the weight needs a ~33 mm lever, so the wall rotates bottom-in until something at the bottom (headers, cables, the 8 x 16-20 mm bulk cap) touches the wall: ~(34-15)/700 mm ~ 1.5 deg for the full wall, ~4-5 deg for a single row while the top row is hung first. Nothing in the export set reaches the wall at the bottom. "One cleat per module row, 240 mm apart" contradicts "lower rows hang from the joiners": rows 2-3's top holes (row 0, y = 7.5 mm) carry the vertical-seam joiners, so no hanger can go there, and a cleat behind them touches nothing (it sits 22 mm behind the board). The hanger plate is 4 mm, so the documented M3 x 8 has 8 - 4 - 1.6 = 2.4 mm of thread in the boss, on the screws that carry the whole wall (~8 kg / 10 hangers ~ 7.8 N each, plus a prying moment ~7.8 N x 28 mm about the board's top edge 7.35 mm above the screw, ~30 N screw tension, sustained).
- **Fix:** (a) add a `standoff()` part (a 24 x 30 x 3 mm plate with one M3 hole and a post 34 mm deep = STANDOFF + CLEAT_T, felt-pad end) screwed into the bottom row's bottom holes (row 14, 22.5 mm above the bottom edge); (b) hanger plate 3.0 mm (same as the joiner: M3 x 8 then has 3.4 mm, like everywhere else); (c) rewrite Mounting: one cleat for the top row, standoffs on the bottom row, lower rows on the joiners; drop "one cleat per row". (d) Recommend PETG for frames that go on the wall (PLA creeps under the sustained screw tension).
- **Cost:** ~25 lines CAD, 1 export, a paragraph of docs.

### 3. Board screws bottom out: M3 x 5 into a 3.55 mm blind hole leaves 0.15 mm
- **Severity:** minor (can leave a board unclamped, or strip/push the boss cap)
- **Where:** `fliphex_cad.py` frame() lines 292-300 (boss top `zb` = -8.0, hole depth `zb - z0 - 0.8` = 3.55 mm); `params.yaml` screw_board/screw_rig.
- **Evidence:** computed from the CAD: boss 4.35 mm tall, hole 3.55 mm. M3 x 5 through 1.6 mm board = 3.4 mm; M3 x 8 through the 3 mm joiner = 3.4 mm. ISO length tolerance for a 5 mm screw is about +/-0.24 mm (js15), JLC board thickness +/-10 % (1.44 mm), and the hole's blind end is a 2.6 mm bridge that sags ~0.1 mm: worst case the screw needs ~3.8 mm. A self-tapper that bottoms stops clamping the board.
- **Fix:** boss cap 0.8 -> 0.5 mm (`extrude(zb - z0 - 0.5)`), hole depth 3.85 mm; leaves 0.45 mm nominal margin. The boss top stays where it is (0.75 mm below the swept circle), so nothing else changes.
- **Cost:** one number.

### 4. Rig: M3 x 6 through the 4 mm base gives 2.0 mm of plastic thread, and the base comes off for every coil swap
- **Severity:** minor (strips after a few of the 6-10 swaps that R5/R8 need)
- **Where:** `fliphex_cad.py` coil_base() line 422-423; `stage-0-rig.md` Buy list and Assemble step 5.
- **Evidence:** 6 - 4.0 = 2.0 mm engagement in a 3.55 mm hole (4 threads in PLA); M3 x 8 would bottom out (4.0 > 3.55).
- **Fix:** counterbore the base's three holes Ø6.5 x 1.0 mm from the back (`cboreHole` or a second cut): M3 x 6 then engages 3.0 mm with 0.55 mm to spare (0.85 mm with fix 3).
- **Cost:** 2 lines.

### 5. Rig collars stand 0.175 mm from the frame walls
- **Severity:** minor (same class as the too-tight magnet tunnel)
- **Where:** `fliphex_cad.py` coil_base() lines 412-414 (`COLLAR_T` 0.8, pocket = body + 0.45).
- **Evidence:** sectioned the 3x3 base and frame at 0.5 and 1.5 mm above the base top: six collars are 0.175 mm from the wall on their right, the three in boss cells 0.275 mm from the boss on their left. The frame has to drop over nine collars at once; a 0.8 mm wall prints ~0.84 wide with two 0.42 lines and a collar's outer face also grows by a few hundredths, so ~0.1 mm is left.
- **Fix:** clip each collar's right side the way the last column already is: `min(cx + bx/2 + COLLAR_T, (i + 1) * px - MOD["wall_t"]/2 - 0.4)` (right collar wall 0.575 mm), and keep the boss side at >= 0.4 mm.
- **Cost:** one line.

### 6. The joiner's "asymmetry" and arrow are not real; the top/bottom seam holes are 22.5 / 7.5 mm, not 11.5 / 18.5
- **Severity:** simplification / doc fix
- **Where:** `fliphex_cad.py` joiner() lines 332-341 docstring and arrow; `stage-3-wall.md` "Joiners".
- **Evidence:** PCB holes read from `fliphex_module.kicad_pcb`: side joiner holes at x 18.5 and 228.5 (11.5 / 18.5 from the edges), top/bottom ones at y 7.5 and 217.5 (7.5 / 22.5). Both sum to 30 mm. The plate's holes sit at +/-15 mm from its centre, so it is symmetric and fits either way round; the arrow tells the builder nothing.
- **Fix:** drop the arrow and the "points at the right/bottom module" sentence; say the holes are 30 mm apart across every seam.
- **Cost:** delete 2 lines + 1 sentence.

### 7. The 0.6 mm coil gap is set from nominal numbers; the rotor always runs off-centre toward the coil, and R8 picks the gap with no margin
- **Severity:** minor (risk of a weak board or a rubbing dot after the frame height is fixed; cheap to fix in the procedure)
- **Where:** `params.py` (`coil_top_z`, `pcb_front_z`), `stage-0-rig.md` R1 and R8, `check_fit.py` (centred rotor only).
- **Evidence:** the coil-side magnet's pull on the ferrite (tens of mN; the 67 uN m detent over a ~6 mm lever alone is ~10 mN tangential) is several times the rotor's 8.4 mN weight, so the rotor sits on the coil side of its bore: 0.125 mm radial play (1.25 bore, 1.0 rod) plus 0.05 mm of rod in the 1.1 wall holes = up to 0.175 mm closer to the coil, every dot, always. Other terms (one direction each): coil height spread within a reel ~+/-0.1 (R1 measures 5), solder lift under the CD54 pads on the board +0.03-0.1 (none on the rig), rotor corner/skin print size +/-0.05, frame axle height +/-0.05 (printed PCB-face down; the hole's bottom edge, which carries the rod, prints true). Board bow can only open the gap (the walls stand on the board everywhere). Net: nominal 0.6 is really ~0.43-0.55, worst case ~0.25-0.3 close side; no rub at 0.6, and the rig sees the same eccentricity, so R4/R5 results are real. But: (a) R8 says "the largest gap that still passes R5 -> coil.gap", which leaves no margin for a board coil that ends up 0.1-0.2 mm farther (shorter coil, solder, rig vs board differences); (b) R8's nominal shim gaps assume a 4.5 mm coil, while R1 will measure the real one. CAD check (frame 3x3 vs rotor shifted, 10-170 deg in 4 deg steps): shifts of 0.175 mm down or 0.10/0.14 down+back give 0 mm3 against ribs and bosses; 0.175 straight back touches only the stop boss at 170 deg (0.002 mm3), 0.25 down touches the boss side of the groove (0.016 mm3): the groove's radial clearance (0.175) equals the play, so it is the first thing to touch.
- **Fix:** R8: write the real gap as `6.10 - coil height - shim` (base top to axle 5.10 mm) and record it; set `coil.gap` one shim step (0.2 mm) below the largest passing gap; set `coil.body_h` from the tallest of the R1 coils, not the mean. Add one shifted case (0.175 mm toward the coil and down) to `check_fit.py`.
- **Cost:** 3 doc lines, ~5 lines of check code.

### 8. The seven unwired rig coils (and their shims) are not held down; the magnet lifts them
- **Severity:** minor (a coil lifted 0.6 mm jams its rotor; R6 tilts the block)
- **Where:** `stage-0-rig.md` Assemble step 3 ("each with a drop of glue under it"); `fliphex_cad.py` coil_base() / shim().
- **Evidence:** the coil (~0.5 g, 5 mN) sits loose on a loose shim in a pocket with 0.225 mm side play; the magnet's pull on the core is many times its weight (finding 7). "A drop of glue under it" fixes the coil to the shim only, and the shim's centre hole and slots sit right over the base's through-holes, so glue there runs out the back instead of bonding the shim to the floor. The wired coils are fine (taped leads pull them down).
- **Fix:** say "a drop of CA on the pocket floor beside the centre hole, press the shim in, a drop on the shim, then the coil". (Glue is acceptable here: these seven coils only supply ferrite and never come out.)
- **Cost:** one sentence.

### 9. The fit coupon tests nothing of the frame except the 0.8 mm wall hole
- **Severity:** improvement (would catch finding 1 in a 15 min print instead of a 4 h frame)
- **Where:** `fliphex_cad.py` fit_coupon(); `stage-0-rig.md` section 3.
- **Evidence:** read the coupon: rod/filament/magnet holes, a 2.0 mm fin and a 0.8 mm fin with horizontal holes. No 0.4 mm edge wall, no stop boss, no M3 boss. The 0.4 mm wall is exactly what disappears with Bambu's classic generator (finding 1), and the rig's M3 x 6 engages only 2 mm (finding 4), so the 16x16 frame's 3.4 mm self-tapped boss is first tried on the 4 h frame.
- **Fix:** add a third fin 0.4 mm thick (= wall_t/2) with one 1.1 mm hole and one stop boss, and one boss (5.6 / 2.6 hole, 3.85 deep) on the coupon's plate. Test lines: "the 0.4 fin shows in the slicer preview and prints" and "an M3 x 5 through a 1.6 mm scrap (or 2 layers of card) pulls tight, out and in 3 times".
- **Cost:** ~10 lines CAD, 2 table rows.

### 10. "Bend or cut the rod ends flush" (Stage 2): a bent end stops the modules butting on the wall
- **Severity:** minor (doc)
- **Where:** `stage-2-module.md` step 5; `stage-3-wall.md` "Modules butt edge to edge".
- **Evidence:** the rod's end sits in the 0.4 mm edge wall at the module's edge; the neighbour's edge wall touches it at the seam with its holes on the same axis. A bent 1 mm rod end stands 1 mm+ proud of the edge and holds the modules apart (a visible 1 mm seam). Cut flush, the neighbours' rods butt end to end and keep each other from walking out, which is the only axial retention the rods have (friction in the 1.1 mm holes otherwise).
- **Fix:** "Cut the rod ends flush and file off the burr (don't bend them: modules butt at the seams)."
- **Cost:** one sentence.

## Checked and fine
- Frame boss positions = PCB mounting holes on both boards (9 on the 16x16, 3 on the 4x4; 0.000 mm offset, read from the routed .kicad_pcb).
- No front-side part touches the frame on either board (frame sectioned at 0.05/1.0/1.55/1.65/2.5/4.0 mm above the board vs every courtyard): closest 0.35-0.4 mm (TSSOP/SOT-23-5 near ribs), coils 1.2 mm from walls and 0.5 mm from the right stiffener (0.35 mm with a 6.1 mm max-size coil).
- Parts under the lifted left stiffener: only SOT-23 MOSFETs and 0603 resistors (<= 1.25-1.3 mm) under a 1.6 mm lift, ~3 mm from a rib; right/top/bottom stiffeners have nothing under them.
- No THT pad (J1, J2, J3, C1) sits under a wall, rib or boss.
- Back-side parts clear the joiner and hanger plates (nearest: C1 4.8 mm from the left-seam joiner at row 13).
- `check_print.py`: frames, coil base, fit coupon, joiner, hanger, cleat and shims all closed and without mid-air islands.
- Cleat/hook geometry: matching 45 deg bevels, self-locking; the top cleat 12.5 mm below the display top as documented.
- 240 mm frame on the 256 mm bed: fits with a 5 mm brim; clear of the front purge line.
- Axle height is consistent through the chain: frame PCB face to axle 12.35 mm = 7.25 + 0.6 + 4.5 (params.py); on the rig, pocket floor 1.0 below the base top + 1.0 shim puts the coil's bottom at the PCB plane, so the 1.0 shim is the design gap and 0.8 / 1.2 give 0.8 / 0.4.
- Frame print orientation (build.py `single`, PCB face on the bed): the bosses' blind ends are 2.6 mm bridges, the axle holes' load-bearing bottom edges print true; the edge stiffeners start 1.6 mm up as 13.8 mm bridges between ribs/walls tied to the edge strip (check_print passes); boss annulus 1.5 mm prints solid with 2+2 loops.
- Rotor eccentricity vs frame (CAD, see finding 7): 0.175 mm down or down-and-back clears every rib and boss from 10 to 170 deg.
- Coil base pockets 6.25 x 5.65 take nominal coils easily and max-size 6.1 x 5.5 with ~0.075 mm per side (R1 measures them first); shim and pocket slots line up; lead slots (2 mm wide, under the pads at +/-1.0-3.4 mm vs pads at +/-2.15) take Dupont-size leads.
- Coil swap path (unscrew 3 screws, lift the frame with its rotors on the rods, swap, re-seat) works; the 0.175 mm collar clearance (finding 5) is the only snag.
- Seams: boards are 239.7 mm (0.15 mm inside the frame outline, read from Edge.Cuts), so frames butt and boards don't; frame shrink (~0.1-0.2 % -> up to 0.5 mm over 240) is taken up by the 3.3 mm joiner holes; joiner plates make the board backs coplanar, so the front step is board thickness tolerance (+/-0.16) well under the 0.5 mm test limit.
- Warping: an open 0.8-1.2 mm egg crate on textured PEI has little shrink stress; no concern for PLA or PETG.
