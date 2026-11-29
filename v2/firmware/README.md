# Firmware

```
esphome/     configs for the ESP32-S3 (default) and ESP32-C6, and the ESPHome
             component in components/fliphex: fliphex_display.* (the ESPHome side) and
             fhx_* (the portable C++17 engine, no ESP-IDF: layout, frame encoder, flip
             engine, effects, calibration, scenes, 5x7 font, electrical model)
tests/       host tests (17) + dump_bitmap (PCB cross-check); they build the same fhx_* files
sim/         flipsim (C++, runs the real engine) + serve.py/viewer.html (browser view)
tools/       check_bitmap.py (firmware == PCB)
```

![simulator](sim/sim_screenshot.png)

## What it does

- **Flips only what changed.** The engine keeps the believed physical state of every
  dot. `commit()` diffs the new target against it, so unchanged dots are never pulsed.
  After power-up every dot is "unknown" and gets pulsed once (`resync()`).
- **Flip effects.** The order of the queued flips is the effect: `fastest`, `raster`,
  `column_wipe`, `random` (dissolve), `center_out`, `diagonal`, `rain`,
  `sparkle` (all ON before OFF). Batches still fill up with up to `max_parallel` coils
  (one row per module, same polarity) within a look-ahead window, so effects keep
  their shape at full speed.
- **Hardware-safe pulses.** A pulse polarity selects one driver group. P-FET bits are
  active low. A dot can't be re-pulsed for 150 ms while it is still swinging. The
  coil currents in one pulse add up to at most 85 % of `supply_amps` (the 5 V
  supply's rating; each coil's current comes from `coil_ohms`), so a stronger coil
  or a smaller supply means fewer coils per pulse, never an overloaded supply.
  Widths are clamped to 1-60 ms (the hardware limiter stops at ~70 ms).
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

`esphome/fliphex.yaml` exposes:

| entity / service | does |
|---|---|
| select **Scene**, select **Flip effect** | switch content and transition |
| text **Message** | scrolls text |
| number **Pulse width**, **Coils per pulse**, **Gauge value** | live tuning. Pulse width and Coils per pulse are THE knobs: the YAML's `pulse_ms` / `max_parallel` are only their first values, and they keep your setting across reboots |
| switch **Quiet mode** | one coil at a time and slow frames (night) |
| buttons **Resync all dots**, **Save calibration**, **Identify modules**, **Limiter test (PULSE high 2 s)** | |
| sensors **Flips per minute**, **Pending flips**, **Coil energy** | telemetry |
| services `show_text`, `show_bitmap` (base64 1 bpp), `set_pixel`, `trim_pixel`, `trim_module`, `test_pixel`, `save_calibration` | automations, calibration. `set_pixel` switches to the `manual` scene, where the dots you set stay set; `test_pixel` pulses only its own dot |
| `time: homeassistant` | feeds the clock scene |

Example automation: when the washer finishes, call `esphome.fliphex_show_text` with
`text: "LAUNDRY"`. For live data, set Scene to `lambda` and edit the `lambda:`
block, which already prints an HA temperature sensor in an 8 px font.

## Build and run

**Host tests and simulator (any Linux/macOS with CMake):**

```bash
cmake -S firmware -B firmware/build && cmake --build firmware/build
./firmware/build/fliphex_tests                           # 17 tests, 0 failures
python3 firmware/tools/check_bitmap.py firmware/build/dump_bitmap   # PCB wiring == firmware
cmake -S firmware -B firmware/build-rel -DCMAKE_BUILD_TYPE=Release && cmake --build firmware/build-rel
python3 firmware/sim/serve.py --grid 5x3                 # open http://127.0.0.1:8080
```

The simulator runs the real engine and scenes on a virtual 5 x 3 wall. Every pulse
goes through the electrical model, and the status line shows `electrical errors 0`.
Click dots to toggle them, pick scenes and effects, and try `Coils/pulse` and
`Pulse ms` to see the speed and energy trade-off.

**ESP32-S3 or ESP32-C6 (ESPHome ≥ 2025.x, ESP-IDF framework):**

```bash
cd firmware/esphome
cp secrets.yaml.example secrets.yaml         # add Wi-Fi
esphome run fliphex.yaml                     # ESP32-S3; USB the first time, then OTA
esphome run fliphex_c6.yaml                  # or: ESP32-C6
```

| file | for |
|---|---|
| `fliphex.yaml` / `fliphex_c6.yaml` | the wall on an ESP32-S3 / ESP32-C6: chip and pins only |
| `fliphex_common.yaml` | everything else (scenes, Home Assistant entities, modules); edit this one. Module size, coils per pulse, pulse width, `coil_ohms` and `supply_amps` are substitutions a board file can override |
| `rig_pixel.yaml` / `rig_pixel_c6.yaml` | the Stage 0 loose-coil rig (coils in a printed base, DRV8833) on an S3 / C6 |
| `fliphex_block4x4.yaml` | the 4x4 board (Stage 1): `fliphex.yaml` with one 4x4 module, 4 coils per pulse, plus a supply-dip sensor on GPIO4 |
| `rig_common.yaml` | the Stage 0 loose-coil rig itself: pulse buttons (centre, neighbour, both at once), sweep, crosstalk test, 5-minute heat test, supply monitor, and a **Parallel channels** switch that drives the centre coil from both DRV8833 channels (for a 330 µH coil) |

On dual-core chips (the S3) the component pins the flip engine to core 1, so Wi-Fi and
the network stack on core 0 never delay a pulse edge. On the single-core C6 it shares
the core and relies on its higher task priority.

Verification status, all against **ESPHome 2026.11.1**:

- `esphome config` passes for all five configs (the wall on S3 and C6, the 4x4 board, and the Stage 0 loose-coil rig on S3 and C6).
- `esphome compile --only-generate` produces `main.cpp` with every component file
  copied into the build tree (rechecked for `rig_pixel.yaml` and `fliphex_block4x4.yaml`
  after the latest changes).
- The component compiles with `-fsyntax-only` (C++20) against ESPHome's headers on the
  host target; the 17 host tests pass (`firmware/tests`), including the supply-current
  budget and the single-dot `test_pixel`.
- The **ESP32-S3 / C6 compile and link were not run here**, because the Espressif
  toolchain download (dl.espressif.com) is blocked in this environment. Expect possible
  small fixes on your first `esphome run`.

## Calibration (Stage 1 and every module)

1. **Global width:** run `test_pixel(x, y, on, ms)` on a few dots from 6 ms upward in
   2 ms steps (**Developer tools → Actions** in Home Assistant). Note the shortest
   width that flips 20 times out of 20 in both directions. Set **Pulse width** to
   about 1.5x that.
2. **Hard case:** set the 8 neighbours of a dot to the target colour first
   (`set_pixel`; they stay set in the `manual` scene), then flip the dot with `test_pixel`. If it fails at 1.5x, the coil value is too
   high (research/README.md §3.5).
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
