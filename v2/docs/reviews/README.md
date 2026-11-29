# Design review, 2026-11-29 (in progress)

Five independent reviewers checked the design at commit `afd3f60`, one area each.
Each writes its verified findings here as it goes, so nothing is lost if the session
stops early:

| file | area |
|---|---|
| `rotor.md` | the rotor halves: printing, clearances, magnets, assembly, stop groove, weight |
| `structure.md` | frames, rig coil base, shims, fit coupon, joiners, hangers, cleat, frame-to-board fit |
| `electronics.md` | circuit, both boards, JLCPCB BOM / CPL / gerbers |
| `firmware.md` | ESPHome component and configs, coil safety, pins, tests |
| `physics-plan.md` | flip physics with the current rotor, stage pages, buy lists, docs consistency |

**Status: findings not yet triaged.** Nothing in these files has been applied to the
design. The next step is to check each finding, fix the real ones (with a decision-log
entry each), and ask the owner before anything that changes what they buy or print.
