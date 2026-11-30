#include "ffl_engine.h"

#include <algorithm>
#include <cmath>

namespace flipflaps {

static const char* kOrderNames[] = {"fastest", "raster", "column_wipe", "random",
                                    "center_out", "diagonal", "rain", "sparkle"};

const char* flip_order_name(FlipOrder o) {
  const unsigned i = unsigned(o);
  return i < unsigned(FlipOrder::Count) ? kOrderNames[i] : "?";
}

bool flip_order_from_name(const std::string& n, FlipOrder* o) {
  for (unsigned i = 0; i < unsigned(FlipOrder::Count); ++i)
    if (n == kOrderNames[i]) { *o = FlipOrder(i); return true; }
  return false;
}

static inline uint32_t hash32(uint32_t x) {
  x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16;
  return x;
}

Engine::Engine(Layout& layout, DriveBus& bus, Calibration& cal, EngineConfig cfg)
    : layout_(layout), bus_(bus), cal_(cal), cfg_(cfg), enc_(layout) {
  layout_changed();
}

void Engine::layout_changed() {
  const uint16_t w = layout_.width(), h = layout_.height();
  target_.resize(w, h);
  physical_.resize(w, h);
  known_.resize(w, h);
  ready_at_.assign(size_t(w) * h, 0);
  overrides_.clear();
  ever_pulsed_.assign(size_t(w) * h, 0);
  pending_.clear();
  batch_.clear();
  state_ = State::Idle;
  cal_.resize(layout_);
  enc_.idle_frame(&frame_);
  // make sure nothing is driven
  bus_.set_pulse(false);
  bus_.shift(frame_.data(), frame_.size());
  bus_.latch();
}

float Engine::coil_amps(uint16_t module) const {
  const float r = layout_.types[layout_.modules[module].type].coil_ohms + cfg_.series_ohms;
  return std::max(0.0f, cfg_.supply_volts - cfg_.diode_volts) / r;
}

float Engine::order_key(int x, int y, bool to_on) const {
  const float W = std::max<uint16_t>(1, layout_.width()), H = std::max<uint16_t>(1, layout_.height());
  switch (order_) {
    case FlipOrder::Raster: return y * W + x;
    case FlipOrder::ColumnWipe: return x * H + y;
    case FlipOrder::Random: return float(hash32(uint32_t(x * 7919 + y * 104729) ^ seed_) & 0xFFFFFF);
    case FlipOrder::CenterOut: {
      const float dx = x - (W - 1) / 2.0f, dy = y - (H - 1) / 2.0f;
      return std::sqrt(dx * dx + dy * dy);
    }
    case FlipOrder::Diagonal: return float(x + y);
    case FlipOrder::Rain: return y + float(hash32(uint32_t(x) ^ seed_) % uint32_t(H));
    case FlipOrder::Sparkle:
      return (to_on ? 0.0f : 1e7f) + float(hash32(uint32_t(x * 7919 + y * 104729) ^ seed_) & 0xFFFFF);
    case FlipOrder::Fastest:
    default: {
      // group by module and row so batches fill up
      PixelAddr a;
      if (!layout_.locate(x, y, &a)) return 0;
      return float(a.module) * 65536.0f + float(a.row) * 256.0f + float(a.col);
    }
  }
}

void Engine::commit() {
  seed_ = hash32(seed_ + 0x632BE5ABu);
  pending_.clear();
  const uint16_t w = layout_.width(), h = layout_.height();
  for (int y = 0; y < h; ++y)
    for (int x = 0; x < w; ++x) {
      PixelAddr a;
      if (!layout_.locate(x, y, &a)) continue;
      const bool t = target_.get(x, y);
      int in_flight = -1;  // -1 none, 0 heading away from target, 1 heading to target
      for (const auto& f : batch_)
        if (f.x == x && f.y == y && !f.done) in_flight = (f.to_on == t) ? 1 : 0;
      if (in_flight == 1) continue;
      if (in_flight == 0 || !known_.get(x, y) || physical_.get(x, y) != t)
        pending_.push_back(Pending{uint16_t(x), uint16_t(y), t, order_key(x, y, t)});
    }
  std::stable_sort(pending_.begin(), pending_.end(), [](const Pending& a, const Pending& b) { return a.key < b.key; });
  stats_.pending = uint32_t(pending_.size());
  // a pulse_one width only applies while its pixel is still pending
  overrides_.erase(std::remove_if(overrides_.begin(), overrides_.end(), [&](const WidthOverride& o) {
                     const uint16_t w = layout_.width();
                     for (const auto& p : pending_)
                       if (size_t(p.y) * w + p.x == o.idx) return false;
                     return true;
                   }),
                   overrides_.end());
}

void Engine::pulse_one(int x, int y, bool on, uint32_t width_us) {
  if (x < 0 || y < 0 || x >= int(layout_.width()) || y >= int(layout_.height())) return;
  const size_t idx = size_t(y) * layout_.width() + x;
  overrides_.erase(std::remove_if(overrides_.begin(), overrides_.end(),
                                  [&](const WidthOverride& o) { return o.idx == idx; }),
                   overrides_.end());
  overrides_.push_back(WidthOverride{idx, std::max(cal_.min_us, std::min(cal_.max_us, width_us))});
  target_.set(x, y, on);
  forget(x, y);  // commits: this pixel is pulsed even if it already shows `on`
}

void Engine::resync() {
  known_.clear();
  commit();
}

void Engine::forget(int x, int y) {
  if (x < 0 || y < 0 || x >= int(layout_.width()) || y >= int(layout_.height())) return;
  known_.set(x, y, false);
  commit();
}

bool Engine::build_batch(uint32_t now) {
  batch_.clear();
  if (pending_.empty()) return false;
  const size_t nmod = layout_.modules.size();
  std::vector<int> mod_row(nmod, -1);
  std::vector<uint8_t> mod_count(nmod, 0);
  std::vector<uint8_t> col_used;  // per module bitset of columns, 256 cols max
  const size_t window = (order_ == FlipOrder::Fastest) ? pending_.size()
                                                        : std::min<size_t>(pending_.size(), cfg_.lookahead);
  int polarity = -1;
  std::vector<size_t> take;
  float amps = 0;
  for (size_t i = 0; i < window && batch_.size() < cfg_.max_parallel; ++i) {
    const Pending& p = pending_[i];
    const size_t idx = size_t(p.y) * layout_.width() + p.x;
    if (ever_pulsed_[idx] && !after(now, ready_at_[idx])) continue;
    if (polarity < 0) polarity = p.to_on ? 1 : 0;
    if ((p.to_on ? 1 : 0) != polarity) continue;
    PixelAddr a;
    if (!layout_.locate(p.x, p.y, &a)) continue;
    if (mod_row[a.module] >= 0 && mod_row[a.module] != a.row) continue;
    if (mod_count[a.module] >= cfg_.max_per_module) continue;
    // supply current budget (one coil always goes, so a weak supply is slow, not stuck)
    const float ia = coil_amps(a.module);
    if (cfg_.max_coil_amps > 0 && !batch_.empty() && amps + ia > cfg_.max_coil_amps) continue;
    amps += ia;
    mod_row[a.module] = a.row;
    mod_count[a.module]++;
    uint32_t w = cal_.pulse_us(a, p.to_on);
    for (auto o = overrides_.begin(); o != overrides_.end(); ++o)
      if (o->idx == idx) { w = o->width_us; overrides_.erase(o); break; }
    batch_.push_back(InFlight{a, p.x, p.y, p.to_on, w, false});
    take.push_back(i);
  }
  if (batch_.empty()) return false;
  batch_set_ = polarity == 1;
  for (auto it = take.rbegin(); it != take.rend(); ++it) pending_.erase(pending_.begin() + long(*it));
  stats_.pending = uint32_t(pending_.size());
  return true;
}

void Engine::encode_current(std::vector<uint8_t>* frame) const {
  std::vector<ActiveCoil> coils;
  for (const auto& f : batch_)
    if (!f.done) coils.push_back(ActiveCoil{f.addr});
  enc_.encode(batch_set_, coils, frame);
}

void Engine::finish_pixel(InFlight& f, uint32_t now) {
  f.done = true;
  physical_.set(f.x, f.y, f.to_on);
  known_.set(f.x, f.y, true);
  const size_t idx = size_t(f.y) * layout_.width() + f.x;
  ready_at_[idx] = now + std::max<uint32_t>(cfg_.pixel_cooldown_us, uint32_t(cfg_.cooldown_widths) * f.width_us);
  ever_pulsed_[idx] = 1;
  stats_.flips++;
  stats_.energy_j += cfg_.supply_volts * coil_amps(f.addr.module) * f.width_us * 1e-6;
}

uint32_t Engine::tick(uint32_t now) {
  switch (state_) {
    case State::Idle: {
      if (hold_) return 5000;
      if (!build_batch(now)) {
        if (pending_.empty()) return 20000;   // nothing to do; poll at 50 Hz
        return 2000;                          // waiting on a dot's cooldown
      }
      encode_current(&frame_);
      bus_.set_pulse(false);
      bus_.shift(frame_.data(), frame_.size());
      bus_.latch();
      bus_.set_polarity(batch_set_);
      state_ = State::Armed;
      t_next_ = now + cfg_.settle_us;
      return cfg_.settle_us;
    }
    case State::Armed: {
      if (!after(now, t_next_)) return t_next_ - now;
      bus_.set_pulse(true);
      t_pulse_start_ = now;
      stats_.pulses++;
      if (obs_) {
        PulseEvent ev{now, batch_set_, {}};
        for (const auto& f : batch_) ev.coils.push_back({f.addr, f.width_us});
        obs_(ev, obs_ctx_);
      }
      state_ = State::Pulsing;
      uint32_t first = UINT32_MAX;
      for (const auto& f : batch_) first = std::min(first, f.width_us);
      t_next_ = now + first;
      return first;
    }
    case State::Pulsing: {
      if (!after(now, t_next_)) return t_next_ - now;
      const uint32_t elapsed = now - t_pulse_start_;
      bool any_left = false, changed = false;
      uint32_t next = UINT32_MAX;
      for (auto& f : batch_) {
        if (f.done) continue;
        if (f.width_us <= elapsed + cfg_.release_quantum_us / 2) { finish_pixel(f, now); changed = true; }
        else { any_left = true; next = std::min(next, f.width_us); }
      }
      if (!any_left) {
        bus_.set_pulse(false);
        enc_.idle_frame(&frame_);
        bus_.shift(frame_.data(), frame_.size());
        bus_.latch();
        batch_.clear();
        state_ = State::Gap;
        t_next_ = now + cfg_.gap_us;
        return cfg_.gap_us;
      }
      if (changed) {  // staged release: drop finished coils, keep the rest
        encode_current(&frame_);
        bus_.shift(frame_.data(), frame_.size());
        bus_.latch();
      }
      t_next_ = t_pulse_start_ + next;
      return int32_t(t_next_ - now) > 0 ? t_next_ - now : 0;
    }
    case State::Gap: {
      if (!after(now, t_next_)) return t_next_ - now;
      state_ = State::Idle;
      return 0;
    }
  }
  return 1000;
}

}  // namespace flipflaps
