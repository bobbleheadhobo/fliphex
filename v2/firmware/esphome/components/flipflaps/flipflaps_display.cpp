#include "flipflaps_display.h"

#include "esphome/core/application.h"
#include "esphome/core/log.h"

#ifdef USE_ESP32
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "esp_timer.h"
#include "esp_rom_sys.h"
#endif

namespace esphome {
namespace flipflaps_wall {

static const char *const TAG = "flipflaps";
static constexpr size_t CAL_MAX_BYTES = 16384;  // NVS blob (~4000 pixels)

// ------------------------------------------------------------------ bus
void GpioBus::shift(const uint8_t *bytes, size_t n) {
  // contract (core/hal.h): bytes[0] is nearest the controller, so send the
  // last byte first, MSB first.
  for (size_t i = n; i-- > 0;) {
    const uint8_t b = bytes[i];
    for (int bit = 7; bit >= 0; --bit) {
      data->digital_write((b >> bit) & 1);
      clk->digital_write(true);
      delayMicroseconds(1);
      clk->digital_write(false);
    }
  }
}

void GpioBus::latch() {
  latch_pin->digital_write(true);
  delayMicroseconds(1);
  latch_pin->digital_write(false);
}

// ------------------------------------------------------------------ helpers
struct Lock {
  explicit Lock(void *m) : m_(m) {
#ifdef USE_ESP32
    if (m_) xSemaphoreTake((SemaphoreHandle_t) m_, portMAX_DELAY);
#endif
  }
  ~Lock() {
#ifdef USE_ESP32
    if (m_) xSemaphoreGive((SemaphoreHandle_t) m_);
#endif
  }
  void *m_;
};

static uint32_t now_us() {
#ifdef USE_ESP32
  return (uint32_t) esp_timer_get_time();
#else
  return micros();
#endif
}

// ------------------------------------------------------------------ setup
void FlipFlapsDisplay::setup() {
  for (auto *p : {bus_.data, bus_.clk, bus_.latch_pin, bus_.pol, bus_.pulse}) {
    p->setup();
    p->digital_write(false);
  }
  layout_.add_type(::flipflaps::module_type_flipflaps(rows_, cols_));
  for (auto &p : placements_) layout_.add_module({0, (int16_t) p.x, (int16_t) p.y, (uint8_t) (p.rotated ? 2 : 0)});
  std::string err = layout_.validate();
  if (!err.empty()) {
    ESP_LOGE(TAG, "Layout error: %s", err.c_str());
    this->mark_failed();
    return;
  }
  ::flipflaps::EngineConfig cfg;
  cfg.max_parallel = max_parallel_;
  cfg.max_per_module = max_per_module_;
  cfg.supply_volts = supply_v_;
  cfg.max_coil_amps = supply_a_ * 0.85f;   // headroom for the logic and the controller
  layout_.types[0].coil_ohms = coil_ohms_;
  cal_.base_us = (uint32_t) (pulse_ms_ * 1000.0f);
  engine_.reset(new ::flipflaps::Engine(layout_, bus_, cal_, cfg));
  player_.reset(new ::flipflaps::Player(*engine_));
  draw_.resize(layout_.width(), layout_.height());

  // calibration from flash. One key for every layout: deserialize() keeps each
  // module whose size matches and starts an added module at the defaults
  pref_ = global_preferences->make_preference<std::array<uint8_t, CAL_MAX_BYTES>>(fnv1_hash("flipflaps-cal"));
  auto blob = std::unique_ptr<std::array<uint8_t, CAL_MAX_BYTES>>(new std::array<uint8_t, CAL_MAX_BYTES>());
  if (pref_.load(blob.get())) {
    uint32_t len = (*blob)[0] | ((*blob)[1] << 8) | ((*blob)[2] << 16);
    if (len > 0 && len + 3 <= CAL_MAX_BYTES) {
      std::vector<uint8_t> v(blob->begin() + 3, blob->begin() + 3 + len);
      ESP_LOGI(TAG, "Calibration %s", cal_.deserialize(v) ? "loaded" : "invalid, using defaults");
    }
  }

  if (quiet_) apply_quiet_();
  set_scene(start_scene_);  // planned now, pulsed once start() is called (on_boot)

#ifdef USE_ESP32
  mutex_ = xSemaphoreCreateMutex();
#if !defined(CONFIG_FREERTOS_UNICORE) && \
    ((defined(configNUMBER_OF_CORES) && configNUMBER_OF_CORES > 1) || \
     (defined(portNUM_PROCESSORS) && portNUM_PROCESSORS > 1))
  // dual-core chips (ESP32-S3, ESP32): run the pulse engine on core 1, so Wi-Fi
  // and the network stack (core 0) never delay a pulse edge
  xTaskCreatePinnedToCore(&FlipFlapsDisplay::task_trampoline, "flipflaps", 6144, this, 5, nullptr, 1);
#else
  xTaskCreate(&FlipFlapsDisplay::task_trampoline, "flipflaps", 6144, this, 5, nullptr);
#endif
#endif
  // No resync: the engine starts with every dot unknown, so the first frame
  // pulses them all, after on_boot has applied the saved pulse width.
}

void FlipFlapsDisplay::start() {
  if (!engine_) return;
  ready_ = true;
}

void FlipFlapsDisplay::task_trampoline(void *self) { static_cast<FlipFlapsDisplay *>(self)->engine_task(); }

// Pulse timing runs in its own task so Wi-Fi / API work in loop() cannot
// stretch a pulse. tick() says how long it wants to sleep.
void FlipFlapsDisplay::engine_task() {
#ifdef USE_ESP32
  for (;;) {
    uint32_t wait = 5000;
    if (ready_ && !hold_bus_) {
      Lock l(mutex_);
      wait = engine_->tick(now_us());
    }
    if (wait >= 2000) vTaskDelay(pdMS_TO_TICKS(wait / 1000 - 1));
    else if (wait > 0) esp_rom_delay_us(wait);
    else taskYIELD();
  }
#endif
}

void FlipFlapsDisplay::loop() {
  if (!engine_) return;
  if (!ready_ && millis() > 15000) ready_ = true;   // a config without start() in on_boot
#ifndef USE_ESP32
  // host builds: run the engine inline
  for (int i = 0; ready_ && !hold_bus_ && i < 50; ++i) {
    uint32_t w = engine_->tick(now_us());
    if (w > 1000) break;
    delayMicroseconds(w);
  }
#endif
  const uint32_t now = millis();
  if (scene_name_ != "lambda" && scene_name_ != "manual" && player_) {
    Lock l(mutex_);
    player_->update(now);
  }
  if (now - last_stats_ms_ >= 10000) {
    Lock l(mutex_);
    const auto &st = engine_->stats();
    flips_per_min_ = (st.flips - last_flips_) * 60000.0f / std::max<uint32_t>(1, now - last_stats_ms_);
    last_flips_ = st.flips;
    stats_pending_ = st.pending;
    energy_j_ = st.energy_j;
    last_stats_ms_ = now;
  }
}

// update(): the display lambda (if scene == "lambda") draws into draw_
void FlipFlapsDisplay::update() {
  if (!engine_ || scene_name_ != "lambda") return;
  draw_.clear();
  this->do_update_();
  publish_target();
}

void FlipFlapsDisplay::draw_absolute_pixel_internal(int x, int y, Color color) {
  if (x < 0 || y < 0 || x >= draw_.width() || y >= draw_.height()) return;
  draw_.set(x, y, color.is_on() != invert_);
}

void FlipFlapsDisplay::publish_target() {
  if (!engine_) return;
  Lock l(mutex_);
  engine_->target() = draw_;
  engine_->commit();
}

// ------------------------------------------------------------------ API
void FlipFlapsDisplay::set_scene(const std::string &name) {
  if (!engine_) {               // called before setup (a restored select): remember it
    start_scene_ = name;
    return;
  }
  const bool was_manual = scene_name_ == "manual";
  scene_name_ = name;
  if (name == "lambda" || name == "manual") {
    Lock l(mutex_);
    player_->stop();
    // manual: start from what the dots show now, then only set_pixel changes it
    if (name == "manual" && !was_manual) draw_ = engine_->target();
    return;
  }
  auto s = ::flipflaps::make_scene(name);
  if (!s) {
    ESP_LOGW(TAG, "Unknown scene '%s'", name.c_str());
    return;
  }
  Lock l(mutex_);
  player_->play(std::move(s), millis(), random_uint32());
}

void FlipFlapsDisplay::set_order(const std::string &name) {
  if (!engine_) return;
  Lock l(mutex_);
  ::flipflaps::FlipOrder o;
  if (name == "auto") {
    player_->follow_scene_order = true;
  } else if (::flipflaps::flip_order_from_name(name, &o)) {
    player_->follow_scene_order = false;
    engine_->set_order(o);
  }
}

void FlipFlapsDisplay::set_text(const std::string &t) {
  if (!engine_) return;
  Lock l(mutex_);
  if (player_->scene()) player_->scene()->set_text(t);
}
void FlipFlapsDisplay::set_value(float v) {
  if (!engine_) return;
  Lock l(mutex_);
  if (player_->scene()) player_->scene()->set_value(v);
}
void FlipFlapsDisplay::set_time(int h, int m, int s) {
  if (!engine_) return;
  Lock l(mutex_);
  if (player_->scene()) player_->scene()->set_time(h, m, s);
}

void FlipFlapsDisplay::show_bitmap_base64(const std::string &b64, int w, int h) {
  // 1 bpp, rows top to bottom, MSB = leftmost pixel, row stride = ceil(w/8)
  if (!engine_ || w <= 0 || h <= 0) return;
  w = std::min(w, (int) layout_.width());     // a bigger image is cropped (and can't run the heap out)
  h = std::min(h, (int) layout_.height());
  std::vector<uint8_t> raw(b64.size() * 3 / 4 + 4);
  raw.resize(base64_decode(b64, raw.data(), raw.size()));
  ::flipflaps::Bitmap img(w, h);
  const int stride = (w + 7) / 8;
  for (int y = 0; y < h; ++y)
    for (int x = 0; x < w; ++x) {
      size_t i = size_t(y) * stride + x / 8;
      if (i < raw.size()) img.set(x, y, raw[i] & (0x80 >> (x & 7)));
    }
  set_scene("image");
  Lock l(mutex_);
  if (player_->scene()) player_->scene()->set_image(img);
}

bool FlipFlapsDisplay::pixel_on(int x, int y) {
  if (!engine_) return false;
  Lock l(mutex_);
  return engine_->target().get(x, y);
}

void FlipFlapsDisplay::set_pixel(int x, int y, bool on) {
  if (!engine_) return;
  // "manual" keeps every dot set this way (the display lambda would redraw
  // the whole buffer every update_interval)
  if (scene_name_ != "manual") set_scene("manual");
  draw_.set(x, y, on);
  publish_target();
}

void FlipFlapsDisplay::resync() {
  if (!engine_) return;
  Lock l(mutex_);
  engine_->resync();
}

void FlipFlapsDisplay::set_pixel_trim(int x, int y, bool set_pol, int percent) {
  ::flipflaps::PixelAddr a;
  if (!engine_ || !layout_.locate(x, y, &a)) return;
  Lock l(mutex_);
  cal_.set_trim(a, set_pol, (uint8_t) std::max(10, std::min(250, percent)));
}

void FlipFlapsDisplay::set_module_trim(int module, int percent) {
  if (!engine_) return;
  Lock l(mutex_);
  cal_.set_module_trim(module, (uint8_t) std::max(10, std::min(250, percent)));
}

void FlipFlapsDisplay::save_calibration() {
  if (!engine_) return;
  std::vector<uint8_t> v;
  {
    Lock l(mutex_);
    v = cal_.serialize();
  }
  if (v.size() + 3 > CAL_MAX_BYTES) {
    ESP_LOGE(TAG, "Calibration too large (%u bytes)", (unsigned) v.size());
    return;
  }
  auto blob = std::unique_ptr<std::array<uint8_t, CAL_MAX_BYTES>>(new std::array<uint8_t, CAL_MAX_BYTES>());
  (*blob)[0] = v.size() & 0xFF;
  (*blob)[1] = (v.size() >> 8) & 0xFF;
  (*blob)[2] = (v.size() >> 16) & 0xFF;
  std::copy(v.begin(), v.end(), blob->begin() + 3);
  // a flash write stalls every task, so no pulse may be running
  pause();
  ESP_LOGI(TAG, "Calibration saved (%u bytes): %s", (unsigned) v.size(), pref_.save(blob.get()) ? "ok" : "FAILED");
  global_preferences->sync();
  resume();
}

void FlipFlapsDisplay::pause() {
  if (!engine_) return;
  {
    Lock l(mutex_);
    engine_->set_hold(true);
  }
  // let a pulse in progress end (the engine task ends it on time)
  for (int i = 0; i < 200; ++i) {
    {
      Lock l(mutex_);
      if (!engine_->pulsing()) return;
#ifndef USE_ESP32
      engine_->tick(now_us());
#endif
    }
    delay(1);
  }
}

void FlipFlapsDisplay::resume() {
  if (!engine_) return;
  Lock l(mutex_);
  engine_->set_hold(false);
}

void FlipFlapsDisplay::on_shutdown() {
  // reboot / OTA: end any pulse and leave every switch off
  if (!engine_) return;
  hold_bus_ = true;
  bus_.set_pulse(false);
  ::flipflaps::FrameEncoder enc(layout_);
  std::vector<uint8_t> f;
  enc.idle_frame(&f);
  bus_.shift(f.data(), f.size());
  bus_.latch();
}

void FlipFlapsDisplay::set_quiet(bool q) {
  quiet_ = q;                 // a restored switch can call this before setup()
  if (!engine_) return;
  Lock l(mutex_);
  apply_quiet_();
}

void FlipFlapsDisplay::apply_quiet_() {
  // quiet: one coil at a time and slower frames (a gentle patter)
  engine_->config().max_parallel = quiet_ ? 1 : max_parallel_;
  player_->min_frame_ms = quiet_ ? 4000 : 0;
}

void FlipFlapsDisplay::set_runtime_pulse_ms(float ms) {
  if (!engine_) return;
  Lock l(mutex_);
  cal_.base_us = (uint32_t) (std::max(1.0f, std::min(cal_.max_us / 1000.0f, ms)) * 1000.0f);
}

void FlipFlapsDisplay::set_runtime_parallel(int n) {
  if (!engine_) return;
  Lock l(mutex_);
  max_parallel_ = std::max(1, n);
  apply_quiet_();             // quiet mode keeps its one coil
}

void FlipFlapsDisplay::flip_test_pixel(int x, int y, bool on, float ms) {
  // Calibration helper: pulse one pixel with exactly `ms` (no trims), even if it
  // already shows that colour. The engine task sends it like any pulse.
  ::flipflaps::PixelAddr a;
  if (!engine_ || !layout_.locate(x, y, &a)) return;
  Lock l(mutex_);
  if (scene_name_ != "manual") {
    player_->stop();
    scene_name_ = "manual";
    draw_ = engine_->target();
  }
  draw_.set(x, y, on);
  engine_->pulse_one(x, y, on, (uint32_t) (std::max(0.0f, ms) * 1000.0f));
}

void FlipFlapsDisplay::identify_modules() {
  if (!engine_) return;
  set_scene("manual");        // "lambda" would be redrawn by the next update()
  draw_.clear();
  ::flipflaps::Canvas cv(draw_);
  for (size_t m = 0; m < layout_.modules.size(); ++m) {
    const auto &pl = layout_.modules[m];
    const auto &t = layout_.types[pl.type];
    cv.rect(pl.x, pl.y, t.cols, t.rows, true, false);          // module outline
    cv.text(pl.x + 2, pl.y + 2, std::to_string(m), true, 1);  // chain index
    if (pl.rotation == 2) cv.pixel(pl.x + t.cols - 3, pl.y + t.rows - 3, true);
  }
  publish_target();
}

void FlipFlapsDisplay::limiter_test(int x, int y, uint32_t ms) {
  ::flipflaps::PixelAddr a;
  if (!engine_ || !layout_.locate(x, y, &a)) return;
  set_scene("manual");        // no scene may start new flips meanwhile
  {
    Lock l(mutex_);
    if (!engine_->idle()) {
      ESP_LOGW(TAG, "Limiter test skipped: flips still pending; wait a few seconds and press it again");
      return;
    }
    hold_bus_ = true;
    ::flipflaps::FrameEncoder enc(layout_);
    std::vector<uint8_t> f;
    enc.encode(true, {::flipflaps::ActiveCoil{a}}, &f);
    bus_.shift(f.data(), f.size());
    bus_.latch();
    bus_.set_polarity(true);
    bus_.set_pulse(true);
  }
  ESP_LOGW(TAG, "Limiter test: PULSE held high for %u ms on (%d,%d)", (unsigned) ms, x, y);
  this->set_timeout("limiter", ms, [this, x, y]() {
    Lock l(mutex_);
    bus_.set_pulse(false);
    ::flipflaps::FrameEncoder enc(layout_);
    std::vector<uint8_t> f;
    enc.idle_frame(&f);
    bus_.shift(f.data(), f.size());
    bus_.latch();
    hold_bus_ = false;
    engine_->forget(x, y);    // the test may have flipped this dot: pulse it back to its target
    ESP_LOGW(TAG, "Limiter test done");
  });
}

void FlipFlapsDisplay::dump_config() {
  ESP_LOGCONFIG(TAG, "FlipFlaps flip-dot display");
  ESP_LOGCONFIG(TAG, "  Size: %dx%d (%u modules of %dx%d)", layout_.width(), layout_.height(),
                (unsigned) layout_.modules.size(), rows_, cols_);
  ESP_LOGCONFIG(TAG, "  Chain bytes: %u", (unsigned) layout_.chain_bytes());
  ESP_LOGCONFIG(TAG, "  Pulse: %.1f ms, max parallel %d (%d per module), supply %.1f V %.1f A", pulse_ms_,
                max_parallel_, max_per_module_, supply_v_, supply_a_);
  LOG_PIN("  Data: ", bus_.data);
  LOG_PIN("  Clock: ", bus_.clk);
  LOG_PIN("  Latch: ", bus_.latch_pin);
  LOG_PIN("  Polarity: ", bus_.pol);
  LOG_PIN("  Pulse: ", bus_.pulse);
}

}  // namespace flipflaps_wall
}  // namespace esphome
