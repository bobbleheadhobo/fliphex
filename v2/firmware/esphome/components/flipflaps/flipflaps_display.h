#pragma once
// ESPHome glue for the FlipFlaps flip-dot wall. The portable engine is in the
// ffl_* files (the portable engine; the host tests build the same files).
#include <memory>
#include <string>
#include <vector>

#include "esphome/components/display/display_buffer.h"
#include "esphome/core/component.h"
#include "esphome/core/hal.h"
#include "esphome/core/preferences.h"

#include "ffl_engine.h"
#include "ffl_scenes.h"
#include "ffl_canvas.h"

namespace esphome {
namespace flipflaps_wall {

// GPIO bit-banged shift chain. Clock idles low, data valid on rising edge.
class GpioBus : public ::flipflaps::DriveBus {
 public:
  InternalGPIOPin *data{nullptr}, *clk{nullptr}, *latch_pin{nullptr}, *pol{nullptr}, *pulse{nullptr};
  void shift(const uint8_t *bytes, size_t n) override;
  void latch() override;
  void set_polarity(bool set_group) override { pol->digital_write(set_group); }
  void set_pulse(bool on) override { pulse->digital_write(on); }
};

class FlipFlapsDisplay : public display::DisplayBuffer {
 public:
  // ---- configuration (from display.py)
  void set_data_pin(InternalGPIOPin *p) { bus_.data = p; }
  void set_clock_pin(InternalGPIOPin *p) { bus_.clk = p; }
  void set_latch_pin(InternalGPIOPin *p) { bus_.latch_pin = p; }
  void set_polarity_pin(InternalGPIOPin *p) { bus_.pol = p; }
  void set_pulse_pin(InternalGPIOPin *p) { bus_.pulse = p; }
  void set_module_size(int rows, int cols) { rows_ = rows; cols_ = cols; }
  void add_module(int x, int y, bool rotated) { placements_.push_back({x, y, rotated}); }
  void set_pulse_ms(float ms) { pulse_ms_ = ms; }
  void set_max_parallel(int n) { max_parallel_ = n; }
  void set_max_per_module(int n) { max_per_module_ = n; }
  void set_supply(float v, float ohms) { supply_v_ = v; coil_ohms_ = ohms; }
  void set_supply_amps(float a) { supply_a_ = a; }
  void set_start_scene(const std::string &s) { start_scene_ = s; }
  void set_invert(bool v) { invert_ = v; }

  // ---- runtime API (call from YAML lambdas / HA services)
  void set_scene(const std::string &name);   // "lambda" = draw with the display lambda,
                                             // "manual" = keep what set_pixel drew
  std::string get_scene() const { return scene_name_; }
  void set_order(const std::string &name);   // "auto" follows the scene
  void set_text(const std::string &text);
  void set_value(float v);
  void set_time(int h, int m, int s);
  void show_bitmap_base64(const std::string &b64, int w, int h);
  void set_pixel(int x, int y, bool on);
  bool pixel_on(int x, int y);               // what the dot is meant to show now
  // Call from on_boot once the saved settings are applied: until then no pulse
  // goes out (so the first frame already uses the saved pulse width).
  void start();
  // Flash writes stall every task: pause() lets a pulse in progress end and
  // holds new ones until resume(). Used around Save calibration and for OTA.
  void pause();
  void resume();
  void resync();
  void set_pixel_trim(int x, int y, bool set_pol, int percent);
  void set_module_trim(int module, int percent);
  void save_calibration();
  void set_quiet(bool q);
  void set_runtime_pulse_ms(float ms);
  void set_runtime_parallel(int n);
  void flip_test_pixel(int x, int y, bool on, float ms);  // calibration helper
  // Stage 1 safety test (1.10): select one coil and hold PULSE high for `ms`.
  // The module's RC limiter must cut the coil after 55-190 ms (the supply
  // current drops back to idle on a multimeter long before `ms` ends).
  void limiter_test(int x, int y, uint32_t ms);
  // Draw every module's chain index (0 = next to the ESP32) on that module.
  void identify_modules();
  uint32_t pending() const { return stats_pending_; }
  float flips_per_minute() const { return flips_per_min_; }
  float energy_wh() const { return energy_j_ / 3600.0f; }
  float flips_total() const { return (float) last_flips_; }

  // ---- ESPHome hooks
  void setup() override;
  void loop() override;
  void update() override;
  void dump_config() override;
  void on_shutdown() override;
  float get_setup_priority() const override { return setup_priority::PROCESSOR; }
  display::DisplayType get_display_type() override { return display::DisplayType::DISPLAY_TYPE_BINARY; }

 protected:
  int get_width_internal() override { return layout_.width(); }
  int get_height_internal() override { return layout_.height(); }
  void draw_absolute_pixel_internal(int x, int y, Color color) override;
  static void task_trampoline(void *self);
  void engine_task();
  void publish_target();
  void apply_quiet_();

  struct Placement { int x, y; bool rotated; };
  std::vector<Placement> placements_;
  int rows_{16}, cols_{16};
  float pulse_ms_{16}, supply_v_{5}, coil_ohms_{5.5f}, supply_a_{3.0f};
  int max_parallel_{8}, max_per_module_{4};
  bool invert_{false};
  bool quiet_{false};
  volatile bool ready_{false};
  std::string start_scene_{"clock"}, scene_name_;

  GpioBus bus_;
  ::flipflaps::Layout layout_;
  ::flipflaps::Calibration cal_;
  std::unique_ptr<::flipflaps::Engine> engine_;
  std::unique_ptr<::flipflaps::Player> player_;
  ::flipflaps::Bitmap draw_;      // what the lambda / scene drew (ESPHome side)
  bool draw_dirty_{false};
  volatile bool hold_bus_{false};
  void *mutex_{nullptr};
  ESPPreferenceObject pref_;
  uint32_t stats_pending_{0};
  float flips_per_min_{0};
  double energy_j_{0};
  uint64_t last_flips_{0};
  uint32_t last_stats_ms_{0};
};

}  // namespace flipflaps_wall
}  // namespace esphome
