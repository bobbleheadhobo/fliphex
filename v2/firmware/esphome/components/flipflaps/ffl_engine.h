// flipflaps/engine.h - flips only the pixels that differ from the target, in a
// chosen visual order, batching as many coils per pulse as the current
// budget allows. Non-blocking: call tick() often (or from a timer task).
#pragma once
#include <cstdint>
#include <string>
#include <vector>

#include "ffl_bitmap.h"
#include "ffl_calibration.h"
#include "ffl_encoder.h"
#include "ffl_hal.h"
#include "ffl_layout.h"

namespace flipflaps {

enum class FlipOrder : uint8_t {
  Fastest = 0,   // pack batches as tightly as possible
  Raster,        // left->right, top->bottom like a typewriter
  ColumnWipe,    // sweeps left -> right
  Random,        // dissolve
  CenterOut,     // ripples out from the middle
  Diagonal,      // top-left -> bottom-right
  Rain,          // each column falls with its own delay
  Sparkle,       // random, all ON flips before OFF flips
  Count
};
const char* flip_order_name(FlipOrder o);
bool flip_order_from_name(const std::string& n, FlipOrder* o);

struct EngineConfig {
  uint32_t gap_us = 1500;              // after each pulse: coil current decays, supply recovers
  uint32_t settle_us = 30;             // between latch/POL and PULSE
  uint16_t max_parallel = 8;           // coils per pulse, whole chain (supply current)
  uint8_t max_per_module = 4;          // coils per pulse per module (row-line current)
  uint32_t pixel_cooldown_us = 150000; // a pixel is not pulsed again sooner (it is still moving)
  uint16_t cooldown_widths = 30;       // ...nor sooner than this many of its last pulse widths: a coil's
                                       // duty stays <= 1/31 (2 flips/s at 16 ms, the Stage 0 heat test)
  uint16_t lookahead = 48;             // how far down the visual order a batch may reach
  float supply_volts = 5.0f;           // for the energy/power estimate
  float series_ohms = 0.25f;           // FETs + wiring
  float diode_volts = 0.45f;           // Schottky per coil path
  float max_coil_amps = 0.0f;          // 0 = unlimited; else the coil currents in one pulse add up to
                                       // at most this (the supply's rating less headroom)
  uint32_t release_quantum_us = 500;   // staged-release resolution
};

struct EngineStats {
  uint64_t flips = 0, pulses = 0;
  double energy_j = 0;
  uint32_t pending = 0;
};

class Engine {
 public:
  Engine(Layout& layout, DriveBus& bus, Calibration& cal, EngineConfig cfg = {});

  // Call after the layout changes (modules added). Every pixel becomes
  // "unknown" and will be pulsed once toward the target.
  void layout_changed();

  // Forget what one pixel shows, so the next commit() pulses it (and only it).
  void forget(int x, int y);
  // Pulse one pixel toward `on` with exactly `width_us` (clamped to the
  // calibration's min/max; trims don't apply), even if it already shows it.
  // The engine sends it like any other pulse, cooldown included.
  void pulse_one(int x, int y, bool on, uint32_t width_us);
  // Hold: no new pulse starts (one in progress still ends on time). For flash
  // writes, which stall every task and would stretch a pulse.
  void set_hold(bool h) { hold_ = h; }
  bool pulsing() const { return state_ != State::Idle; }

  Bitmap& target() { return target_; }
  const Bitmap& physical() const { return physical_; }
  bool known(int x, int y) const { return known_.get(x, y); }

  void set_order(FlipOrder o) { order_ = o; }
  FlipOrder order() const { return order_; }
  EngineConfig& config() { return cfg_; }

  // Re-plan from the current target (call after drawing into target()).
  void commit();
  // Forget what we believe is shown; every pixel is pulsed toward target.
  void resync();
  // Advance the state machine. Returns microseconds until it wants the next
  // call (0 = call again immediately). `now` wraps every ~71 minutes; fine.
  uint32_t tick(uint32_t now_us);
  bool idle() const { return state_ == State::Idle && pending_.empty(); }
  const EngineStats& stats() const { return stats_; }

  // Optional observer (simulator, sound effects, telemetry).
  struct PulseEvent {
    uint32_t t_us;
    bool set_polarity;
    std::vector<std::pair<PixelAddr, uint32_t>> coils;  // address, width
  };
  void set_pulse_observer(void (*fn)(const PulseEvent&, void*), void* ctx) { obs_ = fn; obs_ctx_ = ctx; }

  // Estimated current of one coil at the configured supply.
  float coil_amps(uint16_t module) const;

 private:
  struct Pending {
    uint16_t x, y;
    bool to_on;
    float key;
  };
  struct WidthOverride {
    size_t idx;
    uint32_t width_us;
  };
  struct InFlight {
    PixelAddr addr;
    uint16_t x, y;
    bool to_on;
    uint32_t width_us;
    bool done;
  };
  enum class State : uint8_t { Idle, Armed, Pulsing, Gap };

  float order_key(int x, int y, bool to_on) const;
  bool build_batch(uint32_t now);
  void encode_current(std::vector<uint8_t>* frame) const;
  void finish_pixel(InFlight& f, uint32_t now);
  static bool after(uint32_t a, uint32_t b) { return int32_t(a - b) >= 0; }

  Layout& layout_;
  DriveBus& bus_;
  Calibration& cal_;
  EngineConfig cfg_;
  FrameEncoder enc_;
  FlipOrder order_ = FlipOrder::Fastest;

  Bitmap target_, physical_, known_;
  std::vector<uint32_t> ready_at_;    // per wall pixel: no pulse before this time
  std::vector<uint8_t> ever_pulsed_;
  std::vector<WidthOverride> overrides_;  // pulse_one widths still to send
  bool hold_ = false;
  std::vector<Pending> pending_;
  std::vector<InFlight> batch_;
  bool batch_set_ = true;
  State state_ = State::Idle;
  uint32_t t_pulse_start_ = 0, t_next_ = 0;
  uint32_t seed_ = 0x9E3779B9u;
  EngineStats stats_;
  void (*obs_)(const PulseEvent&, void*) = nullptr;
  void* obs_ctx_ = nullptr;
  std::vector<uint8_t> frame_;
};

}  // namespace flipflaps
