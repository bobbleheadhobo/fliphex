# Roadmap

> **The pixel is now a hinged flap ([decisions 40-42](../docs/decision-log.md)).** Stage 0 is
> rewritten for it; Stages 1-3 still describe the octagon rotor and will be updated with
> Stage 0's results (the boards move each coil under its hinge, the frame becomes a flap base).

Four stages. Each looks like the final design, and its results go back into
[`params.yaml`](../params.yaml) before the next one is ordered or printed (the CAD,
boards and configs regenerate from it). Each stage has one page: buy, print,
assemble, test, in build order.

| stage | what you build | about | decides |
|---|---|---|---|
| **[0. Flap rig](stage-0-rig.md)** | fit coupon, a 3x3 block of real-size flaps, coil base; 2 loose coil pairs on a DRV8833 driver | $40, 1-2 weekends | the print clearances; **does a real-size flap flip**; the coil and magnet pair, gap, rod and pulse width |
| **[1. 4x4 board](stage-1-board.md)** | a 16-dot board, factory-assembled with the coil Stage 0 picked | $60-75, 1-2 weekends | the circuit (drivers, diodes, limiter, supply), the array (crosstalk, many coils per pulse) and the firmware |
| **[2. First module](stage-2-module.md)** | one 16x16 board + frame + 256 rotors | ~$190 incl. a spare assembled board (JLCPCB's minimum is 5 PCBs, 2 assembled), ~2 weekends incl. 18 h printing | everything at full size; a working panel |
| **[3. Wall](stage-3-wall.md)** | 14 more modules in batches of 5, joiners, hangers, cleats | $63-69 per module, at your pace | - |

**Why the rig first:** the coil value is the design's biggest unknown
([research §4](../research/README.md#4-calculated-vs-must-measure)). On the rig a coil
swaps in a minute; on a board it means desoldering 16 coils or reordering. Stage 0 also
shows whether the rotor flips at all before ~$65 of boards is spent.

**Tools:** a soldering iron, a multimeter, calipers (~$15), and the ESP32, which
measures the supply dip itself; coil heating is read as a resistance change. Power for
everything: your 5 V 10 A supply through a 5 A inline fuse
([power and wiring rules](../electronics/README.md#power-and-wiring-rules)).

**Tests** are numbered by stage: 0.1-0.6 and R1-R11 on the rig, 1.1-1.13 on the 4x4
board, 2.1-2.5 on the module, 3.1-3.4 on the wall. Costs:
[cost-model.md](cost-model.md). Why things are the way they are:
[decision log](../docs/decision-log.md).
