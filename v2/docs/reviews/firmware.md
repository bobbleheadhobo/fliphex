Status: done
Checked so far (second reviewer continued from here; see the end of this line): host unit tests (ASan/UBSan), check_bitmap.py, `esphome config` on all 5 top-level YAMLs, a host-platform ESPHome build and run of fliphex_common.yaml + the component (4x4 layout) with the GPIO trace decoded back into coils, engine/encoder/calibration/display code paths, rig YAML, pins vs docs, stage pages vs entity names. ESP32 compile not possible here (dl.espressif.com blocked by the proxy, re-checked: still 403). Second reviewer: re-ran host tests (17/17), engine-task timing on ESP32 (1 kHz tick, vTaskDelay/busy-wait split, mutex hold times), scenes on 4x4 and 16x16 (rendered on the host), per-coil flip rates of the Stage 1 heating test (host sim), Quiet mode vs Coils per pulse, rig scripts (heat, sweep, crosstalk), crash/reset mid-pulse, preferences size, stage 1-3 test tables vs the firmware.

# Firmware review (commit afd3f60)

Ranked, most serious first.

## 1. The wall and 4x4 configs don't compile: API variable `on` becomes `True`
- **Severity:** blocker
- **Where:** `v2/firmware/esphome/fliphex_common.yaml:51-53` (`set_pixel`) and `:60-62` (`test_pixel`)
- **Evidence:** YAML 1.1 reads the bare key `on` as the boolean true. The `esphome config` dump shows the variable as `'True': type: bool`, and the generated main.cpp registers the service fields `{"set_pixel", "x", "y", "True"}`. Compiling the generated main.cpp (host platform, ESPHome 2026.11.1) fails with `fliphex_common.yaml:53:29: error: 'on' was not declared in this scope` (and the same at 62:35). So `fliphex.yaml`, `fliphex_c6.yaml` and `fliphex_block4x4.yaml` all fail at the owner's first `esphome run` (Stage 1 assembly step 5). `esphome config` passes, which is why it wasn't caught; the README's checks never compiled main.cpp.
- **Fix:** rename the variable (e.g. `white: bool`) in both actions and their lambdas; update `test_pixel(x, y, on, ms)` in firmware/README.md calibration step 1. Verified: with the rename the host build compiles and links.
- **Cost:** 4 lines + one doc line.

## 2. Boot crash (boot loop, then safe mode): Quiet mode switch restores before the display exists
- **Severity:** blocker
- **Where:** `fliphex_common.yaml:201-210` (Quiet mode, `restore_mode: RESTORE_DEFAULT_OFF`) + `fliphex_display.cpp:284-289` (`set_quiet`); also every other runtime method (`set_order`, `set_scene`, ... all dereference `engine_`/`player_` unguarded).
- **Evidence:** a template switch sets up at priority 798, the display at 400. `Switch::restore()` calls `turn_off()`, which runs `turn_off_action` -> `set_quiet(false)` -> `engine_->config()` with `engine_ == nullptr`. Reproduced: the host build segfaults at boot, gdb backtrace `set_quiet <- TemplateSwitch::write_state <- Switch::turn_off <- Switch::restore <- TemplateSwitch::setup`. The path is platform-independent, so the ESP32 panics on every boot; after 10 attempts ESPHome's safe mode keeps it in OTA-only mode. (The on_boot comment "numbers/switches don't re-run their actions at boot" is wrong for switches.) Same class of bug: if `layout_.validate()` fails, setup returns before creating `engine_`, then the on_boot lambda's `set_order()` dereferences `player_` -> boot loop instead of the logged layout error.
- **Fix:** `if (!engine_) return;` at the top of every public runtime method (set_quiet can store the flag and setup() apply it). No coils are driven before the crash (it happens before the display's setup), so no hardware risk.
- **Cost:** ~15 lines.

## 3. Adding a module wipes every module's saved calibration
- **Severity:** major (Stage 3: re-calibrate everything 14 times)
- **Where:** `fliphex_display.cpp:90`
- **Evidence:** the NVS key is `fnv1_hash("fliphex-cal") ^ (width << 16) ^ height ^ (modules << 8)`. Appending a module changes width/height/count, so `pref_.load()` finds nothing and every trim resets to 100 silently. `Calibration::deserialize()` was written to keep matching modules and default only new ones (README: "A module added later starts with defaults"); the key defeats it. Each old 16 KB blob is also left orphaned in NVS.
- **Fix:** constant key, e.g. `fnv1_hash("fliphex-cal")`; deserialize already rejects mismatched module dimensions.
- **Cost:** 1 line.

## 4. "Identify modules" is erased within a second
- **Severity:** major (Stage 3 test 3.1 can't be done)
- **Where:** `fliphex_display.cpp:329`
- **Evidence:** `identify_modules()` switches to scene `lambda`, but `update()` (every 1 s) clears `draw_` and runs the YAML lambda (the temperature print). Host trace: the outline pulses at 09:02:16, then at 09:02:17 the engine flips it all back off.
- **Fix:** `set_scene("manual")` instead of `"lambda"` (then `draw_.clear()` and draw as now).
- **Cost:** 1 line.

## 5. Board tests and calibration need hundreds of manual action calls
- **Severity:** major (owner's time)
- **Where:** `fliphex_common.yaml` API actions; Stage 1 tests 1.4, 1.5, 1.12; firmware README calibration step 1
- **Evidence:** the board config has only one-shot `test_pixel`. Test 1.4 alone is 4 dots x 7 widths x 20 flips = 560 "Perform action" clicks in HA Developer tools; 1.5 adds 80, 1.12 adds 120, calibration step 1 repeats it. The rig has a "Run sweep" script for exactly this; the board doesn't.
- **Fix:** an API action `sweep_pixel {x, y, ms, count}`: a script that alternates `flip_test_pixel(x, y, true/false, ms)` `count` times each way, 0.6 s apart (copy of the rig's sweep), plus a counter sensor; point 1.4/1.5/1.12/step 1 at it.
- **Cost:** ~20 lines YAML, no C++.

## 6. Current budget is set from the supply (10 A), but a 5 A fuse is in the lead
- **Severity:** major for Stage 3 with a 470/330 µH coil; minor with 1 mH
- **Where:** `fliphex_common.yaml:14` (`supply_amps: "10"`), `fliphex_display.cpp:82`; electronics/README power rules, stage-3 mounting step 4
- **Evidence (calculation, using the engine's own coil-current formula `(5 - 0.45) / (R + 0.25)`):** budget = 0.85 x 10 = 8.5 A per pulse. Continuous flipping (wall resync of 3840 dots, busy scenes) runs at ~80 % duty (16 ms pulse in a ~20 ms cycle: 1.5 ms gap + ~1.25 ms per 120-byte bit-banged shift, two per pulse). 1 mH (0.79 A), 8 coils: 6.3 A peaks -> ~5.6 A RMS (113 % of 5 A). 470 µH (`coil_ohms` 2.4 -> 1.72 A, 4 coils): 6.9 A -> ~6.2 A RMS (123 %). 330 µH (2.0 Ω -> 2.02 A, 4 coils): 8.1 A -> ~7.2 A RMS (145 %) for the ~19 s boot resync of the wall; blade fuses are specified to open somewhere between 0.75 s and 30 min at 135 %. "Coils per pulse" raised to 10 with 1 mH also gives 7.9 A peaks. The 4x4 board (4 coils, 4 pulses per full change) is not affected.
- **Fix:** document `supply_amps` as the smaller of the supply and fuse ratings (set "5" with a 5 A fuse), or specify a 10 A fuse for the wall (the 16 AWG pair carries it). Owner choice.
- **Cost:** doc + substitution.

## 7. Boot resync ignores the restored Pulse width; restored Scene and Flip effect are never applied
- **Severity:** minor
- **Where:** `fliphex_display.cpp:113-114`, `fliphex_common.yaml:19-28`
- **Evidence:** `setup()` (priority 400) starts the engine task and calls `engine_->resync()` with the YAML `pulse_ms`; the on_boot lambda (priority -100) applies the HA "Pulse width"/"Coils per pulse" only after wifi/api/ota/web_server setup. On the 4x4 board the whole resync is 4 pulses (~75 ms), so it can finish at the YAML width: a dot that needs the calibrated width stays wrong and is believed right. Template selects only `publish_state()` their restored option (template_select.cpp `setup_with_restore`), so after a reboot HA shows the restored Scene/Flip effect while the wall runs `clock` / `auto`; on_boot's `set_order("auto")` overrides it explicitly.
- **Fix:** remove `engine_->resync()` from setup (the engine starts with every dot unknown, so the first frame pulses them all anyway, after on_boot) and create the task at the end of setup; in on_boot add `set_scene(...current_option())` and `set_order(...)` (give the Flip effect select an id).
- **Cost:** ~5 lines.

## 8. Coil duty cycle is bounded only by a fixed 150 ms cooldown
- **Severity:** minor
- **Where:** `fhx_engine.h:36`, `fhx_engine.cpp:125`
- **Evidence:** a dot can be re-pulsed every 150 ms, so the worst duty is w/(w+150 ms): 9.6 % at 16 ms, 21 % at 40 ms (the Pulse width maximum), 29 % at 60 ms (test_pixel maximum). The heat tests run at 6.4 % (R11, 4 flips/s) and scene `life` (600 ms frames, 1.8). An HA automation toggling `set_pixel`/`test_pixel` can hold a coil at 2-4x the tested heating; with 330 µH (8 W while on) that is the case R11 is meant to rule out.
- **Fix:** cooldown = max(150 ms, 15 x that pulse's width) -> duty <= 6.25 %, the tested R11 condition (one line in build_batch, plus a test).
- **Cost:** 2 lines + test.

## 9. Firmware's 60 ms ceiling sits at or above the hardware limiter
- **Severity:** minor
- **Where:** `fhx_calibration.h:23` (`max_us = 60000`), `fliphex_display.cpp:293`
- **Evidence:** limiter = 1 µF (X5R; circuit.py itself notes ~30 % less at bias) x 68 k into a 74HC132 Schmitt input: ~62-65 ms nominal, ~45 ms with the derating, and VT- spread moves it further. `test_pixel` and trims up to 250 % can ask for 60 ms, so the hardware may silently cut a requested pulse, and the safety net no longer sits clearly above firmware. (circuit.py's c1u comment still points at "test 2.2"; the limiter test is now 1.10 and doesn't measure the time.)
- **Fix:** `max_us = 40000` (= the HA number's maximum).
- **Cost:** 1 line.

## 10. Limiter test leaves dot (0,0) in a state the engine doesn't know
- **Severity:** minor
- **Where:** `fliphex_display.cpp:342-369`
- **Evidence:** host trace: the 2 s hold pulses (0,0) ON, then `set_pixel(2,2)` pulses only (2,2); the engine still believes (0,0) is OFF, so it stays wrong until resync. The pre-test `while (!engine_->idle()) tick()` also busy-runs every pending flip in the main loop under the mutex (a wall resync there would trip the 5 s task watchdog).
- **Fix:** `engine_->forget(x, y)` in the timeout callback; stop the player and skip the test (log) if many flips are pending.
- **Cost:** 3 lines.

## 11. Stage pages and README name things that don't exist
- **Severity:** minor
- **Where:** stage-2-module.md tests 2.3 and 2.5; firmware/README.md "Example automation"
- **Evidence:** 2.5 reads an "ESP32 uptime sensor": none is defined. 2.3 counts flips "from the HA flips sensor": only "Flips per minute" exists, no total. README example uses `text: "LAUNDRY"`; the variable is `message`. README "C6 relies on its higher task priority": the engine's priority 5 is below Wi-Fi (23) and lwIP (18); it is only above the ESPHome loop (1). On the S3 the engine shares core 1 with ESPHome's loopTask (esp32/core.cpp pins it there); fine because of priority, but not "away from" the loop.
- **Fix:** add `- platform: uptime` and a "Flips total" template sensor (`stats().flips`); fix the example and the C6 sentence.
- **Cost:** ~8 lines.

## 11a. Stage 1 heating test 1.8 cannot fail: scene `life` on a 4x4 barely pulses a coil
- **Severity:** minor (a test that passes for any coil; R11 on the rig still covers the coil itself)
- **Where:** stage-1-board.md test 1.8 ("5 min of scene `life`")
- **Evidence:** host run of the real Player + Engine + `life` on one 4x4 module for 300 s (FakeBus, 4 coils per pulse): the busiest coil got 99 pulses = 0.33 /s (mean 0.28 /s); `checker` gives the same 0.33 /s. R11 runs 4 /s. At 16 ms that is ~0.5 % duty vs 6.4 %, so the board's ΔT is ~12x smaller than the R11 condition and 1.8 passes whatever the coil or the copper does. (16x16 `life`: 0.45 /s max.) Confidence high.
- **Fix:** run 1.8 as R11 does: 1200 flips of one dot at 4 /s. With finding 5's `sweep_pixel` give it a `gap_ms` argument (250 - ms) and use count 600; or a `heat_pixel` script. Pick the dot in the middle of the board (worst neighbour heating).
- **Cost:** 1 extra argument + one table line.

## 11b. Clock (the start scene) is unreadable on one 16x16 module and on the 4x4
- **Severity:** minor (Stage 2 test 2.2 "clock correct" can't pass)
- **Where:** `fhx_scenes.cpp` Clock::render (:185-195), `fliphex_common.yaml:113` (`scene: clock` for every config)
- **Evidence:** rendered on the host: "12:34" is 30 px wide at scale 1 (`text_width` = 6 px/char), centred at x = -6 on a 16-wide module, so it shows "2:3" cut at both edges; on the 4x4 it is a 2-px fragment that flips every minute while the owner is testing.
- **Fix:** when the scale-1 text is wider than the display and h >= 15, draw HH on rows 0-6 and MM on rows 8-14 (12 px each, centred: fits 16x16). Make the start scene a substitution and set `all_off` in fliphex_block4x4.yaml.
- **Cost:** ~6 lines C++, 2 lines YAML.

## 12. Rig: sweep can report a false miss; Parallel channels resets to off
- **Severity:** minor
- **Where:** `rig_common.yaml:110-123` (sweep), `:78-82` (switch)
- **Evidence:** the sweep's first pulse is always ON. After R7 ("centre ON, press Crosstalk") the next sweep's first pulse moves nothing, so the owner counts 39/40 and records a failure. `restore_mode: ALWAYS_OFF` turns parallel mode off on every reboot (each OTA while tuning); with the centre wired to both channels, one channel then carries ~2.1 A, at the DRV8833's 2 A minimum overcurrent trip, so flips fail intermittently and look like a coil problem.
- **Fix:** start the sweep opposite to the last direction pulsed (a global); `RESTORE_DEFAULT_OFF` for the switch.
- **Cost:** 4 lines.

## 13. Pulses stretch during flash writes (OTA, preference sync, Save calibration)
- **Severity:** minor (the limiter caps it at ~45-65 ms; reasoned from ESP-IDF, not measured)
- **Where:** `fliphex_display.cpp:121-134, 265-282`
- **Evidence:** an SPI flash erase disables the cache on both cores; the engine task (flash code) can't run, so a pulse in progress stays on until the erase ends (4 KB sector erase ~45 ms typical, longer worst case). OTA erases sector by sector while scenes keep flipping; a "Pulse width" change syncs to NVS within a minute, possibly mid margin-test.
- **Fix:** pause the engine (wait idle, hold) in `ota: on_begin` and around `save_calibration`; override `on_shutdown()` to drop PULSE and shift the idle frame.
- **Cost:** ~15 lines.

## 14. Small robustness items
- **Severity:** minor
- `show_bitmap` takes any width/height from HA: a large value allocates `w*h/8` bytes and aborts (reboots) on the ESP32 (the host run allocated 112 MB for 30000x30000). Clamp to the layout size (`fliphex_display.cpp:228`). 1 line.
- `test_pixel` says it "bypasses trims" but keeps the module trim (`fliphex_display.cpp:307-310`); after calibration step 4 the tested widths are scaled. Set the module trim to 100 for the pulse too. 2 lines.
- `engine_->resync()`/`set_scene()` in setup run without the mutex after the engine task was created (`:108-114`); moving the task creation to the end of setup removes the race. 1 line.
- Quiet mode is cancelled by touching **Coils per pulse**: `set_runtime_parallel` (`fliphex_display.cpp:296-300`) writes `max_parallel` straight to the engine, so the 1-coil limit is gone while the switch still shows on. Keep a `quiet_` flag and apply `quiet_ ? 1 : max_parallel_`. 2 lines.
- Test 1.7's "Supply minimum (1 s)" samples every 50 ms, a 16 ms pulse is caught with ~1/3 chance per sample, so one all_on/all_off switch on the 4x4 (4 pulses, ~75 ms) often shows no dip. Say "toggle at least 5 times, take the lowest" in 1.7 (or sample during pulses from the engine). Doc line.
- Rig (accepted risk, worth one sentence in R11): the pulse ends only when the loop task leaves its busy-wait (`rig_common.yaml:91-106`) and there is no hardware limiter; a hang inside it would leave the coil on until the 5 s task watchdog (330 µH in parallel mode: ~8 W for 5 s).

## 16. Simplification: give test_pixel its own width instead of swapping the global one
- **Severity:** simplification
- **Where:** `fliphex_display.cpp:302-326`
- **Evidence:** `flip_test_pixel` temporarily overwrites `cal_.base_us` and the pixel trim, then runs the engine synchronously in the main loop for up to 2000 iterations under the mutex. Any other flip still pending in that window also goes out at the test width, and the loop is blocked for the pulse plus up to the 150 ms cooldown.
- **Fix:** an `Engine::pulse_one(x, y, on, width_us)` that queues one pending entry carrying its own width (InFlight already stores a per-coil width); the engine task sends it like any other pulse. Removes the swap/restore and the synchronous loop.
- **Cost:** ~15 lines C++, one test.

## 15. Improvement: clock shows a stopwatch for up to a minute
- **Severity:** improvement
- **Where:** `fliphex_common.yaml:74-82`, `fhx_scenes.cpp` Clock
- **Evidence:** the time is pushed only at second 0, and `set_scene("clock")` makes a fresh Clock that renders elapsed time from 00:00. After every boot or scene change the wall shows a wrong time for up to 60 s and flips twice.
- **Fix:** `on_time: seconds: /1` (or push the time when the scene changes).
- **Cost:** 1 line.

## Checked and fine
- Host build (`-Wall -Wextra`, ASan+UBSan): 17/17 tests pass, no sanitizer reports; flipsim runs.
- `check_bitmap.py`: "bit maps and netlist match". Also traced the chain direction: U1's SER = DATA_B, Q7S -> next SER (circuit.py) vs `GpioBus::shift` (last byte first, MSB first) and FakeBus: consistent; module 0 = nearest the ESP32.
- `esphome config` passes for rig_pixel, rig_pixel_c6, fliphex, fliphex_c6, fliphex_block4x4 (ESPHome 2026.11.1); the 4x4 overrides (4x4, max_parallel 4) reach the display and the HA number.
- Host-platform ESPHome build of fliphex_common + component (after fix 1) compiles, links and runs; decoding the GPIO trace into coils: boot resync one row at a time, <= 4 coils, one polarity per pulse; `test_pixel` pulses only its dot (also when it already shows that colour); `set_pixel` pulses only its dot; limiter test holds exactly one coil for 2 s.
- Engine: PULSE dropped before every non-staged shift; POL changes only with PULSE low, 30 µs settle; staged release only removes coils; one row per module; current budget always lets one coil through; every width path (normal, trims, test_pixel, runtime number) is clamped by `Calibration::pulse_us`.
- Rig: never drives both inputs of a channel high; coasts at pulse end; parallel mode drives AIN1+BIN1 / AIN2+BIN2, matching OUT1+OUT3 / OUT2+OUT4; Neighbour/Both refused in parallel mode; 60 ms clamp; pulses are synchronous inside one script, so they can't overlap; after a reset the DRV8833's internal input pull-downs coast the outputs. Lambda checked in the generated main.cpp.
- Pins: S3 rig 4/5/6/7/15 and board 10-14, ADC GPIO4 = ADC1_CH3; none is a strapping (0, 3, 45, 46), USB (19, 20) or flash/PSRAM (26-37) pin. C6 rig 2/18-21 and board 18-22, ADC GPIO2 = ADC1_CH2; strapping 4/5/8/9/15 and USB 12/13 avoided. YAMLs match stage-0 section 5 and the electronics README table.
- PULSE's 10 k pull-down holds below the 74AHCT input's 0.8 V even against an internal ~45 k pull-up during boot.
- Rotated modules: `layout_roundtrip` test covers rotation 2; `wall_xy`/`locate` consistent.
- Rig entity names match stage-0 tests R2-R11; Stage 1 names (Supply minimum (1 s), Coils per pulse, Limiter test (PULSE high 2 s), Resync all dots) match.
- ESPHome's IDF NVS partition is 0x70000, enough for the 16 KB calibration blob.
- (second reviewer) Engine task timing on ESP32: ESPHome sets CONFIG_FREERTOS_HZ=1000; `vTaskDelay(wait/1000 - 1)` can only wake early, never late by design, and the last < 2 ms is `esp_rom_delay_us`; `tick()` never returns 0 repeatedly; the task always sleeps between pulses, so the idle task runs. Player renders only when the engine is idle, so a scene render never holds the mutex during a pulse; `commit()` uses the lookup table (`locate` O(1)) and is short.
- (second reviewer) Crash or reset mid-pulse: panic/TWDT/esp_restart reset the GPIO matrix, the pins float, the 10 k pull-down drops PULSE; the panic handler's few hundred ms of backtrace before reset is capped by the board limiter; on the rig (no limiter) the coil sees < 1 s, harmless. Bitmap get/set are bounds-checked, so `set_pixel`/`test_pixel` with bad x/y do nothing.
- (second reviewer) Rig heat script: 4 flips/s for 1200 flips, the delay subtracts the pulse width, alternating direction; R2's minimum is sampled inside the pulse loop (`sample()` x 3.128, as the sensor filter). Rig number range 1-60 ms covers R3-R5.
- (second reviewer) Calibration blob: 16 KB fixed buffer on the heap (fine on S3 and C6), per-pixel trims clamped 10-250 %, CRC-checked, dimension-checked per module (so finding 3's one-line fix works). Scene names in the Scene select all exist in `make_scene` (plus lambda/manual).
