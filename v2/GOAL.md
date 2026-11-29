# Goal: Design and plan a DIY flip-dot wall display, end to end

You are the lead engineer on a hobby project in this repository (a fork of
github.com/spoter368/fliphex). Your job is to find the best way to build the
display described below, then produce everything needed to build it: research,
engineering analysis, mechanical design, electronics, firmware, costing, test
plans and build docs. You have wide freedom in how to solve it. Treat the ideas
below as context, not requirements.

## What the owner wants
- **A modular flip-dot display that grows over time.** Start with one small,
  cheap, fully working panel. Add matching panels later until it's a large,
  mesmerizing wall piece (eventually around 1.2 m × 0.7 m).
  - Each module must work on its own and join the others seamlessly.
- **Lowest cost wins.** Cheaper is better at every decision. Compared with
  commercial flip-dot panels, it should be dramatically cheaper.
- **Dense.** Dots as close together as is practical, so it looks like a
  commercial flip-dot panel.
- **Content:** art and animations (patterns, waves, images, Game of Life), and
  live data / smart home through **Home Assistant**.
- **Dot look:** the design decides. Pick the shape and size that packs densest
  and costs least.

## The owner's situation
- **Printer:** Bambu Lab P2S with an AMS, so multi-color prints work. Two-color
  dots can come out of one print. Design printed parts for this printer's bed.
- **Controller:** owns an ESP32-C6. Nothing else has been bought; every other
  part choice is open.
- **Location:** United States. Account for shipping and tariffs on orders from
  China (LCSC/JLCPCB, AliExpress) vs. US suppliers.
- **Skills and tools:** can hand-solder. Has a soldering iron and a multimeter
  only (no bench power supply or oscilloscope). Factory PCB assembly is fine if
  it isn't much more expensive than hand soldering, so compare both.
- **No hand-winding coils.** Pre-made parts are preferred.
- **No spread-out or oversized test rigs.** Prototypes should already look like
  the final design.

## What's been learned so far
- **The original project:** Colton Baldridge's "Fliphex" (Hackaday.io project
  202125; hackaday.io may be blocked from your network) is shelved. His files
  are in this repo; leave them untouched and put new work in this `v2/`
  folder.
  - He tried coils printed as spirals in a 6-layer PCB (`Rev3/PCB/`). Turn
    count barely changed the force.
  - A galvanized steel wire core failed: the dot's magnet stuck to the steel
    and the coil couldn't pull it off.
  - A version with the magnet sitting directly on the PCB over the coil worked
    "decently" but never got past one pixel.
  - His first prototype used off-the-shelf unshielded inductors as the
    electromagnets. It worked, but he found them bulky and expensive in small
    quantities.
  - `Blender/` has a simulation of the display and an ISS-tracker idea.
  - No firmware, controller or multi-pixel wiring was ever built.
- **How commercial flip dots work:** a coil wound on a U-shaped core sits
  behind each dot. A short pulse flips the dot, and the core's leftover
  magnetism holds it with no power. Panels drive coils through a row/column
  grid instead of one driver per pixel.
- **One idea explored in an earlier chat (evaluate it, improve it, or
  replace it):** a cheap radial drum-core inductor lying flat behind each dot,
  with two thin soft-iron pins carrying its magnetism to the dot's edges, and
  small magnets in the dot's edges. Rough guesses were an 18 mm dot at about
  19–22 mm spacing, built as tiles that butt together.
  - Known risks: crosstalk between closely packed neighbors, and whether the
    pins carry enough magnetism.
  - A concept page from that chat is in `v2/docs/archive-concept-build-map.html` (archived)
    (also at https://claude.ai/artifact/EfLbgGvuiYs7jvcuesg64A).
  - None of it has been tested, and no prices or part numbers from that chat
    have been verified.

## What to deliver, all under `v2/` with a README linking everything
1. **Research and direction.**
   - Survey the ways to build a dense, cheap flip-dot pixel without
     hand-winding: coil options, latching method, mechanics, how dense each
     can get, cost per pixel.
   - Compare the options, recommend one, and explain why.
   - Include your own analysis or simulation, with assumptions stated and a
     clear split between what's calculated and what must be measured.
2. **Mechanical design:** parametric CAD for the pixel, the modules, how
   modules join, and wall mounting. Include test fixtures for the first
   prototypes, STL/3MF exports ready for Bambu Studio (two-color where it
   helps), rendered previews, and print settings for the P2S.
3. **Electronics:** whatever architecture you judge best for driving one
   module now and thousands of pixels later from the ESP32-C6 (or argue for a
   different controller). Include schematics, PCB designs where they make
   sense, and a sourced BOM checked against current datasheets, stock and US
   landed prices. Compare hand soldering with factory assembly.
4. **Firmware** for the ESP32-C6:
   - flipping only the pixels that change, with pleasing flip effects and
     animations
   - support for adding modules over time
   - calibration for pulse timing and per-pixel quirks
   - Home Assistant integration
   - tests, and a simulator so it can be developed before hardware exists
5. **Plan:**
   - a staged build roadmap, from a first pixel to a small block that tests
     density to the first module to the full wall
   - a test plan with pass/fail criteria for each stage. Only a multimeter is
     available, so suggest any cheap tool that's truly needed, or use the
     ESP32 itself to measure.
   - a cost model per module and for the full wall
   - a first parts order, kept small and cheap
   - an assembly guide

## How to work
- Make designs parametric, so prototype test results change numbers, not
  whole models.
- Mark clearly what's verified vs. assumed. Never present an untested number
  as fact.
- When a choice is the owner's to make, give a short recommendation with the
  trade-off and keep going with it. Default to the cheaper option.
- Render and check your own CAD and PCB outputs before calling them done.
- Keep a decision log. Commit in logical steps, and don't open pull requests
  unless asked.

## Done when
- The owner can place a small first order and print the first prototype
  parts right away.
- The first module and the path to the full wall are designed, waiting only
  on the numbers the prototypes produce.
