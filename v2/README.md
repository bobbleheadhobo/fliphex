# FlipFlaps: a DIY flip-dot wall

A modular flip-dot display you can print and assemble yourself: 16 x 16-dot modules
(240 mm square) that join seamlessly into a **1.20 x 0.72 m wall of 80 x 48 = 3,840
dots**. Every module runs on its own from a 5 V supply. The wall is driven by one
**ESP32-S3** (the ESP32-C6 works too) and runs **Home Assistant** content. It costs about **$0.25 per dot**
including estimated tariffs, versus ~€1.1 for commercial panels.

![the wall, simulated](mechanical/renders/wall_5x3_life.png)

| | |
|---|---|
| ![pixel section](mechanical/renders/pixel_section.png) | ![module](mechanical/renders/module_iso.png) |
| **One pixel:** a two-colour octagonal rotor with a 3x1 mm disc magnet in each face, flipped by a $0.03 SMD drum inductor standing on the PCB behind it | **One module:** 256 rotors in a printed egg-crate frame on a factory-assembled coil board |

> **The pixel is now a hinged flap ([decisions 40-42](docs/decision-log.md)).** The demo showed
> the octagon rotor rocks after every flip, with no physical on/off state. A flap, half a
> cell wide, turns over like a page and lies flat on a two-colour base either way; its
> demo-size [prototype](prototypes/README.md) passed the hand test. [Stage 0](plan/stage-0-rig.md)
> now tests it at real size. The pictures above and the pages for Stages 1-3 still show
> the octagon rotor; they follow once Stage 0 confirms the flap.

> **Status: designed and simulated, not yet built.** Simulations, CAD, PCB, firmware
> tests and the config checks are done. No hardware exists. Every number that only a
> prototype can confirm is marked **[measure]** and listed in
> [research §4](research/README.md#4-calculated-vs-must-measure). Stage 0, a ~$40
> loose-coil rig, exists to settle the physics ones before any board is ordered.

## Start here

**See it run:** the [FlipFlaps simulator](https://claude.ai/artifact/XajQfVc3pusjCnw1AEV9dr) plays the real firmware in your browser, and the [overview page](https://claude.ai/artifact/QLkBa4jeqeX6GSmN2vK7jd) explains the design (both private links: share them from their Share menu).

**Now:** [Stage 0](plan/stage-0-rig.md), the real-size flap rig. (The seated-rotor
[prototype](prototypes/README.md) can still be tried for comparison.)

The [roadmap](plan/roadmap.md) is one screen; each stage has one page with what to
buy, print, assemble and test, in build order:

0. **[Stage 0, the flap rig](plan/stage-0-rig.md) (~$40):** nine real-size flaps on a
   printed 3x3 block over loose coils. Shows whether the flap flips and picks the coil
   and magnet pair, gap and rod before any board is bought.
1. **[Stage 1, the 4x4 board](plan/stage-1-board.md) (~$60-75):** a factory-assembled
   16-dot board with the chosen coil: the circuit, the array and the firmware.
2. **[Stage 2, the first module](plan/stage-2-module.md) (~$190 with a spare board):** 256 dots, the wall's
   building block.
3. **[Stage 3, the wall](plan/stage-3-wall.md):** 14 more modules, joined and hung.

## How it works, in four lines

- **Pixel:** the rotor turns on a 1 mm rod. Its magnets cling to the coil's ferrite
  (bistable, no power needed), and end stops 10° past the detents preload it. A
  12-20 ms pulse swings it 160° to the other face.
- **Drive:** a row/column matrix (2 Schottky diodes per pixel) with MOSFET line
  drivers and 74HC595s on a factory-assembled board (4 layers, with GND and +5V
  planes). Two separately enabled driver groups make shoot-through impossible, and
  an RC limiter cuts any pulse longer than ~70 ms.
- **Chain:** one 5-wire bus runs through every module. Adding a module is a cable
  plus one YAML line.
- **Firmware:** flips only the dots that change, in a chosen visual order (wipes,
  ripples, dissolves, rain) at up to 8 coils per pulse, with per-dot calibrated
  pulse widths.

## Contents

| area | read | key files |
|---|---|---|
| **Research**: options, comparison, simulation, calculated vs measured | [research/README.md](research/README.md) | `research/sim/*.py`, `results_*.json`, [figure](research/figures/torque_vs_angle.png) |
| **Mechanical**: rotor, frames, joins, wall mount, fixtures, P2S settings | [mechanical/README.md](mechanical/README.md) | `mechanical/cad/flipflaps_cad.py`, `export/*.3mf`, `renders/` |
| **Electronics**: architecture, schematics, PCBs, BOM, hand vs factory | [electronics/README.md](electronics/README.md) | `electronics/schematics/`, `pcb/*/fab/`, `gen/make_pcb.py` |
| **Firmware**: engine, effects, calibration, HA, tests, simulator | [firmware/README.md](firmware/README.md) | `firmware/esphome/components/flipflaps/`, `esphome/flipflaps.yaml`, `sim/serve.py` |
| **Plan**: the stages (buy, print, assemble, test), costs | [roadmap](plan/roadmap.md) · [stage 0](plan/stage-0-rig.md) · [1](plan/stage-1-board.md) · [2](plan/stage-2-module.md) · [3](plan/stage-3-wall.md) · [cost model](plan/cost-model.md) | `plan/costs.yaml`, `plan/cost_model.py` |
| **Demo**: a one-off flip demo with parts on hand (5 mm cube magnets, a relay coil) | [demo_cube](demo_cube/README.md) | `demo_cube/build_demo.py`, `demo_cube/export/` |
| **Decisions** and why | [docs/decision-log.md](docs/decision-log.md) | |
| **One source of numbers** | [params.yaml](params.yaml) (+ `params.py` for derived values) | used by CAD, PCB generator and docs |
| Original brief | [GOAL.md](GOAL.md) (the superseded 8x8-tile concept page is archived in [docs/](docs/archive-concept-build-map.html)) | |

## What is verified, and how

| claim | evidence |
|---|---|
| The solver is sane | [`research/sim/validate.py`](research/sim/validate.py): within 3-5 % of the image method, within 9 % on an iron sphere |
| Rotor + CD54 flips; disc magnets fix crosstalk; the hard case needs ~250-270 A·t (decision 39) | simulation only; see [research](research/README.md) |
| Every coil is addressable both ways with no sneak paths or shoot-through | 21 host tests (`firmware/tests`), plus the electrical model on every simulated pulse |
| PCB wiring matches firmware bit order | `firmware/tools/check_bitmap.py` |
| Both PCBs are fully routed: 0 unconnected, 0 clearance/short/edge errors | KiCad DRC reports in `electronics/pcb/*/fab/` (the 16x16 module is 4 layers, decision 22) |
| ESPHome config and code generation, ESP32-S3 and ESP32-C6 | `esphome config` + `compile --only-generate`, ESPHome 2026.11.1 |
| Printability | the rotor halves, frames and fixtures slice in PrusaSlicer without supports; Bambu Studio not available here |
| **Not verified** | any hardware behaviour, ESP32-S3/C6 compile and link, Bambu Studio's reading of the 3MF part colours, live prices and tariffs |

## Regenerate everything

```bash
python3 mechanical/cad/build.py                      # 3MF plates from params.yaml (--extras: variants)
python3 mechanical/render/scenes.py                  # renders
cmake -S firmware -B firmware/build && cmake --build firmware/build && firmware/build/flipflaps_tests
python3 plan/cost_model.py                           # cost tables
/usr/bin/python3.12 electronics/gen/make_pcb.py --rows 16 --cols 16 --out electronics/pcb/module_16x16/fliphex_module
```

