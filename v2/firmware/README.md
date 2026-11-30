# Firmware

```
esphome/     configs for the ESP32-S3 (default) and ESP32-C6, and the ESPHome
             component in components/flipflaps: flipflaps_display.* (the ESPHome side) and
             ffl_* (the portable C++17 engine, no ESP-IDF: layout, frame encoder, flip
             engine, effects, calibration, scenes, 5x7 font, electrical model)
tests/       host tests (17) + dump_bitmap (PCB cross-check); they build the same ffl_* files
sim/         flipsim (C++, runs the real engine) + serve.py/viewer.html (browser view)
tools/       check_bitmap.py (firmware == PCB)
```

![simulator](sim/sim_screenshot.png)

## What it does

- **Flips only what changed.** The engine keeps the believed physical state of every
  dot. `commit()` diffs the new target against it, so unchanged dots are never pulsed.
  After power-up every dot is "unknown" and gets pulsed once. Nothing is pulsed
  until `on_boot` has applied the saved settings and called `start()`, so even that
  first frame uses your calibrated pulse width.
- **Flip effects.** The order of the queued flips is the effect: `fastest`, `raster`,
  `column_wipe`, `random` (dissolve), `center_out`, `diagonal`, `rain`,
  `sparkle` (all ON before OFF). Batches still fill up with up to `max_parallel` coils
  (one row per module, same polarity) within a look-ahead window, so effects keep
  their shape at full speed.
- **Hardware-safe pulses.** A pulse polarity selects one driver group. P-FET bits are
  active low. A dot rests at least 150 ms (it is still swinging) and at least 30 of
  its last pulse widths before its next pulse, so a coil is on at most 1/31 of the
  time, whatever an automation asks: about 2 flips a second at 16 ms, the Stage 0
  heat test's rate. The coil currents in one pulse add up to at most 85 % of
  `supply_amps` (the smaller of the supply's and the fuse's rating; each coil's
  current comes from `coil_ohms`), so a stronger coil or a smaller supply means fewer
  coils per pulse, never an overloaded supply or fuse. Widths are clamped to 1-40 ms;
  the board's hardware limiter cuts a stuck pulse after 55-190 ms. Flash writes stall
  every task, so Save calibration and OTA updates first let a running pulse end and
  hold new ones (`pause()`), and a reboot drops PULSE before it restarts.
- **Per-pixel calibration.** Width = base × module trim × pixel trim,
  separately for ON and OFF. It is stored in flash with a CRC. A module added later
  starts with defaults. With *staged release*, pixels with different widths still
  share one pulse.
- **Modules over time.** `modules:` in the YAML lists them in chain order with their
  position and an optional 180° rotation. The layout is validated (overlaps, gaps)
  at boot.
- **Scenes:** `life` (toroidal Game of Life, reseeds when it stalls or loops),
  `waves`, `plasma`, `ripple`, `rain`, `lava`, `bounce`, `text` (scrolls),
  `clock`, `gauge` (an HA value), `image` (1-bit bitmap), `checker`
  (calibration), `all_on`/`all_off`, `lambda` (anything ESPHome can draw,
  e.g. HA sensors in a font) and `manual` (keeps the dots set with `set_pixel`).

## Home Assistant

`esphome/flipflaps.yaml` exposes:

| entity / service | does |
|---|---|
| select **Scene**, select **Flip effect** | switch content and transition |
| text **Message** | scrolls text |
| number **Pulse width**, **Coils per pulse**, **Gauge value** | live tuning. Pulse width and Coils per pulse are THE knobs: the YAML's `pulse_ms` / `max_parallel` are only their first values, and they keep your setting across reboots |
| switch **Quiet mode** | one coil at a time and slow frames (night) |
| buttons **Resync all dots**, **Save calibration**, **Identify modules**, **Limiter test (PULSE high 2 s)** | |
| sensors **Flips per minute**, **Flips total**, **Pending flips**, **Coil energy**, **Uptime**, **Sweep flips** | telemetry; Sweep flips counts a running `sweep_pixel` |
| services `show_text`, `show_bitmap` (base64 1 bpp), `set_pixel`, `trim_pixel`, `trim_module`, `test_pixel`, `sweep_pixel`, `save_calibration` | automations, calibration. `set_pixel {x, y, white}` switches to the `manual` scene, where the dots you set stay set. `test_pixel {x, y, white, ms}` pulses only its own dot, at exactly `ms`, even if it already shows that colour. `sweep_pixel {x, y, ms, count, gap_ms}` flips one dot back and forth `count` times each way (first away from what it shows), at least `gap_ms` apart and never closer than the coil's rest time |
| `time: homeassistant` | feeds the clock scene |

Example automation: when the washer finishes, call `esphome.flipflaps_show_text` with
`message: "LAUNDRY"`. For live data, set Scene to `lambda` and edit the `lambda:`
block, which already prints an HA temperature sensor in an 8 px font.

## Build and run

**Host tests and simulator (any Linux/macOS with CMake):**

```bash
cmake -S firmware -B firmware/build && cmake --build firmware/build
./firmware/build/flipflaps_tests                           # 21 tests, 0 failures
python3 firmware/tools/check_bitmap.py firmware/build/dump_bitmap   # PCB wiring == firmware
cmake -S firmware -B firmware/build-rel -DCMAKE_BUILD_TYPE=Release && cmake --build firmware/build-rel
python3 firmware/sim/serve.py --grid 5x3                 # open http://127.0.0.1:8080
```

The simulator runs the real engine and scenes on a virtual 5 x 3 wall. Every pulse
goes through the electrical model, and the status line shows `electrical errors 0`.
Click dots to toggle them, pick scenes and effects, and try `Coils/pulse` and
`Pulse ms` to see the speed and energy trade-off.

**In the browser, no install:** the [FlipFlaps simulator](https://claude.ai/artifact/XajQfVc3pusjCnw1AEV9dr)
runs the same engine compiled to WebAssembly (`sim/wasm_sim.cpp`), and animates each
flip as a flap turning over its hinge. To rebuild it or host it yourself:

```bash
pip install ziglang==0.14.0                     # Zig compiles the C++ to WebAssembly
python3 firmware/sim/web/build_web.py           # flipflaps_sim.wasm + index.html
python3 -m http.server -d firmware/sim/web 8000 # open http://localhost:8000
```

`sim/web/` is a complete static site (`index.html` + `flipflaps_sim.wasm`), so it can
also be served by GitHub Pages or any web host.

**ESP32-S3 or ESP32-C6 (ESPHome ≥ 2025.x, ESP-IDF framework):**

```bash
cd firmware/esphome
cp secrets.yaml.example secrets.yaml         # add Wi-Fi
esphome run flipflaps.yaml                     # ESP32-S3; USB the first time, then OTA
esphome run flipflaps_c6.yaml                  # or: ESP32-C6
```

| file | for |
|---|---|
| `flipflaps.yaml` / `flipflaps_c6.yaml` | the wall on an ESP32-S3 / ESP32-C6: chip and pins only |
| `flipflaps_common.yaml` | everything else (scenes, Home Assistant entities, modules); edit this one. Module size, coils per pulse, pulse width, `coil_ohms` and `supply_amps` are substitutions a board file can override |
| `rig_pixel.yaml` / `rig_pixel_c6.yaml` | the Stage 0 loose-coil rig (coils in a printed base, DRV8833) on an S3 / C6 |
| `flipflaps_block4x4.yaml` | the 4x4 board (Stage 1): `flipflaps.yaml` with one 4x4 module, 4 coils per pulse, plus a supply-dip sensor on GPIO4 |
| `rig_common.yaml` | the Stage 0 loose-coil rig itself (now the flap rig, decision 42): pulse buttons (centre, neighbour, both at once) up to 60 ms, sweep (its first flip always goes away from the centre's last pulse), crosstalk test, 10-minute heat test at the boards' 1/31 duty with a stop button, a 2 s hold of the centre coil to read its current on the multimeter, and the supply monitor |

On dual-core chips (the S3) the component pins the flip engine to core 1, so Wi-Fi and
the network stack on core 0 never delay a pulse edge. On the single-core C6 it shares
the core: its priority (5) is above ESPHome's main loop but below the Wi-Fi and
network tasks, which can make a pulse end a little late; the board's limiter caps any
long stall.

Verification status, all against **ESPHome 2026.11.1**:

- `esphome config` passes for all five configs (the wall on S3 and C6, the 4x4 board, and the Stage 0 loose-coil rig on S3 and C6).
- `esphome compile --only-generate` produces `main.cpp` with every component file
  copied into the build tree (rechecked for `rig_pixel.yaml` and `flipflaps_block4x4.yaml`
  after the latest changes).
- The wall config builds and runs on ESPHome's host platform (the 4x4 layout, with
  Wi-Fi left out); its GPIO trace, decoded back into coils, shows no pulse before
  `on_boot`, a one-dot `test_pixel` and `sweep_pixel`, Identify modules staying on, the
  limiter test holding one coil, and an oversized `show_bitmap` cropped. The 21 host
  tests pass (`firmware/tests`), including the supply-current budget, the duty-cycle
  rest, `pulse_one` and the clock on one module.
- The **ESP32-S3 / C6 compile and link were not run here**, because the Espressif
  toolchain download (dl.espressif.com) is blocked in this environment. Expect possible
  small fixes on your first `esphome run`.

## Calibration (Stage 1 and every module)

1. **Hard-flip width:** the width that matters is the one that flips a dot toward
   the colour all 8 of its neighbours already show. Scene `all_on`, wait until it's
   still, then **Developer tools → Actions** in Home Assistant: `sweep_pixel(x, y, ms,
   10, 600)` on a dot away from the edges, starting at 30 ms and 2 ms shorter each
   time, until a flip to white misses (count by eye; Sweep flips counts the pulses).
   Scene `all_off` and the same for the flips to black. **w_hard** is the longer of
   the two shortest widths that made 10 of 10.
2. **Set Pulse width to about 1.25 x w_hard** (the free flip is shorter: in the model
   ~12 ms against ~19 ms at 1.25 A, so "1.5 x the free width" can fall short). If no
   width up to 40 ms flips the hard case, see Stage 0 R5/R10.
3. **Margin test:** scene `checker` flips every dot every 3 s. Lower **Pulse width**
   step by step. The dots that fail first are your weak dots. Give them
   `trim_pixel(x, y, set_polarity, 130)` and restore the width.
4. **A whole module weaker or stronger** than the rest (wall only): `trim_module(module,
   percent)`, module 0 being the one wired to the ESP32.
5. **Save calibration.** It survives reboots and OTA updates.

A reversed magnet (wrong colour for the drive direction) shows up in step 1. Swap
the pixel in the image, or reprint that rotor.

## Pulse timing details

`Engine::tick(now_us)` is a non-blocking state machine (`Idle → Armed → Pulsing → Gap`).
On the ESP32 it runs in its own FreeRTOS task at priority 5. That task sleeps with
`vTaskDelay` for long waits and `esp_rom_delay_us` for short ones, so Wi-Fi and API
traffic in `loop()` can't stretch a pulse. The ESPHome side draws scenes into a
bitmap and hands it over under a mutex.
