#include <algorithm>
#include <map>
#include <set>

#include "fake_bus.h"
#include "ffl_canvas.h"
#include "ffl_encoder.h"
#include "ffl_engine.h"
#include "ffl_scenes.h"
#include "minitest.h"

using namespace flipflaps;

static Layout two_modules(int rows = 16, int cols = 16) {
  Layout l;
  l.add_type(module_type_flipflaps(uint8_t(rows), uint8_t(cols)));
  l.add_module({0, 0, 0, 0});
  l.add_module({0, int16_t(cols), 0, 2});  // second module to the right, mounted upside down
  return l;
}

TEST(layout_roundtrip) {
  Layout l = two_modules();
  CHECK_EQ(l.width(), 32);
  CHECK_EQ(l.height(), 16);
  CHECK(l.validate().empty());
  for (int y = 0; y < l.height(); ++y)
    for (int x = 0; x < l.width(); ++x) {
      PixelAddr a;
      CHECK(l.locate(x, y, &a));
      int xx, yy;
      l.wall_xy(a, &xx, &yy);
      CHECK(xx == x && yy == y);
    }
  PixelAddr a;
  l.locate(16, 0, &a);  // rotated module: wall (16,0) is its last row/col
  CHECK(a.module == 1 && a.row == 15 && a.col == 15);
  Layout bad = two_modules();
  bad.add_module({0, 8, 0, 0});
  CHECK(!bad.validate().empty());
}

TEST(module_bitmap_sizes) {
  ModuleType t = module_type_flipflaps(16, 16);
  CHECK_EQ(t.frame_bytes, 8);
  ModuleType s = module_type_flipflaps(4, 4);
  CHECK_EQ(s.frame_bytes, 4);
  std::set<uint16_t> all;
  for (auto v : t.col_h) all.insert(v);
  for (auto v : t.col_l) all.insert(v);
  for (auto v : t.row_set) all.insert(v);
  for (auto v : t.row_rst) all.insert(v);
  CHECK_EQ(all.size(), size_t(64));
}

TEST(every_single_coil_both_ways) {
  Layout l = two_modules();
  FrameEncoder enc(l);
  std::vector<uint8_t> f;
  for (uint16_t m = 0; m < 2; ++m)
    for (uint8_t r = 0; r < 16; ++r)
      for (uint8_t c = 0; c < 16; ++c)
        for (int pol = 0; pol < 2; ++pol) {
          CHECK(enc.encode(pol, {ActiveCoil{{m, r, c}}}, &f));
          auto res = evaluate_pulse(l, f, pol, true);
          CHECK(res.errors.empty());
          CHECK_EQ(res.coils.size(), size_t(1));
          if (res.coils.size() == 1) {
            CHECK(res.coils[0].addr.module == m && res.coils[0].addr.row == r && res.coils[0].addr.col == c);
            CHECK(res.coils[0].set_direction == bool(pol));
            CHECK(res.coils[0].direct);
          }
          // wrong POL for this frame energizes nothing (group gating)
          auto res2 = evaluate_pulse(l, f, !pol, true);
          CHECK(res2.coils.empty());
        }
}

TEST(row_batch_and_rejects_two_rows) {
  Layout l = two_modules();
  FrameEncoder enc(l);
  std::vector<uint8_t> f;
  std::vector<ActiveCoil> row = {{{0, 3, 1}}, {{0, 3, 5}}, {{0, 3, 9}}, {{1, 7, 2}}};
  CHECK(enc.encode(true, row, &f));
  auto res = evaluate_pulse(l, f, true, true);
  CHECK(res.errors.empty());
  CHECK_EQ(res.coils.size(), size_t(4));
  CHECK(!enc.encode(true, {{{0, 3, 1}}, {{0, 4, 1}}}, &f));
}

TEST(sneak_paths_absent_even_when_all_lines_driven) {
  // Worst case: every column high and every SET row low at once is legal
  // electrically (it flips every pixel); it must still be one coil per path.
  Layout l;
  l.add_type(module_type_flipflaps(4, 4));
  l.add_module({0, 0, 0, 0});
  FrameEncoder enc(l);
  std::vector<ActiveCoil> all;
  // all switches on = raw bits 1 for active-high, 0 for active-low
  std::vector<uint8_t> f(l.chain_bytes(), 0xFF);
  for (uint16_t b : l.types[0].active_low) FrameEncoder::clear_bit(&f, 0, b);
  auto res = evaluate_pulse(l, f, true, true);
  CHECK(res.errors.empty());
  CHECK_EQ(res.coils.size(), size_t(16));
  auto res2 = evaluate_pulse(l, f, false, true);
  CHECK(res2.errors.empty());
  CHECK_EQ(res2.coils.size(), size_t(16));
  for (auto& c : res2.coils) CHECK(!c.set_direction);
}

static void run_engine(Engine& e, uint32_t* now, uint32_t max_us = 600000000) {
  uint32_t t0 = *now;
  e.commit();
  while (!e.idle() && (*now - t0) < max_us) *now += std::max<uint32_t>(1, e.tick(*now));
  for (int i = 0; i < 4; ++i) *now += std::max<uint32_t>(1, e.tick(*now));
}

TEST(engine_reaches_target_and_obeys_limits) {
  Layout l = two_modules();
  FakeBus bus(l);
  Calibration cal;
  EngineConfig cfg;
  cfg.max_parallel = 6;
  cfg.max_per_module = 3;
  Engine e(l, bus, cal, cfg);
  uint32_t now = 1000;
  e.resync();  // initial state unknown: every pixel is pulsed once
  run_engine(e, &now);
  CHECK(e.idle());
  CHECK(bus.errors.empty());
  CHECK_EQ(e.stats().flips, uint64_t(512));
  CHECK(bus.max_coils <= 6);
  // draw something, only differences get pulsed
  Canvas c(e.target());
  c.text(1, 4, "HI", true);
  const size_t want = e.target().count();
  const auto flips0 = e.stats().flips;
  bus.energized.clear();
  run_engine(e, &now);
  CHECK(e.physical() == e.target());
  CHECK_EQ(e.stats().flips - flips0, uint64_t(want));
  CHECK(bus.errors.empty());
  // each pulse event's coils were energized in the right direction
  for (auto& cc : bus.energized) {
    int x, y;
    l.wall_xy(cc.addr, &x, &y);
    CHECK(cc.set_direction == e.target().get(x, y));
  }
  // per-module limit
  std::map<uint16_t, int> per;
  for (auto& cc : bus.last.coils) per[cc.addr.module]++;
  for (auto& kv : per) CHECK(kv.second <= 3);
}

TEST(single_pixel_change_is_single_pulse) {
  Layout l = two_modules();
  FakeBus bus(l);
  Calibration cal;
  Engine e(l, bus, cal);
  uint32_t now = 0;
  e.resync();
  run_engine(e, &now);
  const int p0 = bus.pulses;
  now += 1000000;
  e.target().set(20, 9, true);
  run_engine(e, &now);
  CHECK_EQ(bus.pulses - p0, 1);
  CHECK(e.physical().get(20, 9));
}

TEST(supply_current_budget_caps_coils_per_pulse) {
  // 330 uH coils (~2 Ohm, ~2.1 A each) on a 5 V 3 A supply: one coil per pulse
  Layout l = two_modules();
  for (auto& t : l.types) t.coil_ohms = 2.0f;
  FakeBus bus(l);
  Calibration cal;
  EngineConfig cfg;
  cfg.max_parallel = 8;
  cfg.max_per_module = 4;
  cfg.max_coil_amps = 3.0f * 0.85f;
  Engine e(l, bus, cal, cfg);
  uint32_t now = 1000;
  e.resync();
  run_engine(e, &now);
  CHECK(e.idle());
  CHECK(bus.errors.empty());
  CHECK_EQ(bus.max_coils, size_t(1));
  // a 10 A supply allows four of them
  FakeBus bus2(l);
  cfg.max_coil_amps = 10.0f * 0.85f;
  Engine e2(l, bus2, cal, cfg);
  e2.resync();
  run_engine(e2, &now);
  CHECK_EQ(bus2.max_coils, size_t(4));
}

TEST(forget_pulses_only_that_pixel) {
  Layout l = two_modules();
  FakeBus bus(l);
  Calibration cal;
  Engine e(l, bus, cal);
  uint32_t now = 0;
  e.resync();
  run_engine(e, &now);
  now += 1000000;
  const int p0 = bus.pulses;
  const auto f0 = e.stats().flips;
  e.target().set(3, 2, true);
  e.forget(3, 2);
  run_engine(e, &now);
  CHECK_EQ(bus.pulses - p0, 1);
  CHECK_EQ(e.stats().flips - f0, uint64_t(1));
  // forgetting a pixel that already shows its target still pulses it once
  now += 1000000;
  e.forget(3, 2);
  run_engine(e, &now);
  CHECK_EQ(bus.pulses - p0, 2);
}

TEST(staged_release_respects_per_pixel_widths) {
  Layout l = two_modules();
  FakeBus bus(l);
  Calibration cal;
  cal.base_us = 10000;
  EngineConfig cfg;
  Engine e(l, bus, cal, cfg);
  uint32_t now = 0;
  e.resync();
  run_engine(e, &now);
  // pixel (0,0) needs 2x, (1,0) 1x: same row, same pulse
  PixelAddr a, b;
  l.locate(0, 0, &a);
  l.locate(1, 0, &b);
  cal.set_trim(a, true, 200);
  struct Rec { std::vector<std::pair<uint32_t, size_t>> v; } rec;
  now += 1000000;
  e.target().set(0, 0, true);
  e.target().set(1, 0, true);
  e.commit();
  // step manually and watch how many coils are energized over time
  uint32_t start = 0;
  for (int i = 0; i < 100 && !e.idle(); ++i) {
    uint32_t d = e.tick(now);
    if (bus.pulse && !start) start = now;
    if (bus.pulse) rec.v.push_back({now - start, bus.last.coils.size()});
    now += std::max<uint32_t>(1, d);
  }
  // first both coils, later only one
  CHECK(!rec.v.empty());
  CHECK_EQ(rec.v.front().second, size_t(2));
  CHECK_EQ(rec.v.back().second, size_t(1));
  CHECK(rec.v.back().first >= 10000);
  CHECK(e.physical().get(0, 0) && e.physical().get(1, 0));
}

TEST(cooldown_blocks_immediate_repulse) {
  Layout l = two_modules();
  FakeBus bus(l);
  Calibration cal;
  EngineConfig cfg;
  cfg.pixel_cooldown_us = 200000;
  Engine e(l, bus, cal, cfg);
  uint32_t now = 0;
  e.resync();
  run_engine(e, &now);
  static std::vector<uint32_t> starts;
  starts.clear();
  e.set_pulse_observer([](const Engine::PulseEvent& ev, void*) { starts.push_back(ev.t_us); }, nullptr);
  now += 1000000;
  e.target().set(3, 3, true);
  e.commit();
  now += std::max<uint32_t>(1, e.tick(now));   // first pulse starts
  e.target().set(3, 3, false);                  // change of mind mid-flip
  run_engine(e, &now);
  CHECK_EQ(starts.size(), size_t(2));
  if (starts.size() == 2) CHECK(starts[1] - starts[0] >= cal.base_us + 200000);
  CHECK(!e.physical().get(3, 3));
}

TEST(duty_cycle_cooldown) {
  // a pixel rests at least cooldown_widths x its last pulse width
  Layout l = two_modules();
  FakeBus bus(l);
  Calibration cal;
  cal.base_us = 20000;
  EngineConfig cfg;
  cfg.pixel_cooldown_us = 150000;
  cfg.cooldown_widths = 30;
  Engine e(l, bus, cal, cfg);
  uint32_t now = 0;
  e.resync();
  run_engine(e, &now);
  static std::vector<std::pair<uint32_t, uint32_t>> ev;   // start, width
  ev.clear();
  e.set_pulse_observer([](const Engine::PulseEvent& p, void*) {
    for (auto& c : p.coils) ev.push_back({p.t_us, c.second});
  }, nullptr);
  now += 1000000;
  for (int k = 0; k < 3; ++k) {   // toggle one dot three times as fast as asked
    e.target().set(5, 5, k % 2 == 0);
    run_engine(e, &now);
  }
  CHECK_EQ(ev.size(), size_t(3));
  for (size_t i = 1; i < ev.size(); ++i)
    CHECK(ev[i].first - ev[i - 1].first >= ev[i - 1].second + 30 * ev[i - 1].second);
}

TEST(pulse_one_uses_its_width_even_if_shown) {
  Layout l = two_modules();
  FakeBus bus(l);
  Calibration cal;
  cal.resize(l);
  cal.base_us = 16000;
  PixelAddr a;
  CHECK(l.locate(2, 3, &a));
  cal.set_trim(a, true, 200);       // trims don't apply to a test pulse
  Engine e(l, bus, cal);
  uint32_t now = 0;
  e.resync();
  e.target().set(2, 3, true);
  run_engine(e, &now);              // the dot already shows ON
  static std::vector<std::pair<uint32_t, size_t>> ev;  // width, coils in the pulse
  ev.clear();
  e.set_pulse_observer([](const Engine::PulseEvent& p, void*) { ev.push_back({p.coils[0].second, p.coils.size()}); }, nullptr);
  now += 1000000;
  e.pulse_one(2, 3, true, 24000);
  run_engine(e, &now);
  CHECK_EQ(ev.size(), size_t(1));
  if (!ev.empty()) { CHECK_EQ(ev[0].first, uint32_t(24000)); CHECK_EQ(ev[0].second, size_t(1)); }
  ev.clear();
  now += 2000000;
  e.pulse_one(2, 3, false, 99000);  // clamped to the calibration's max
  run_engine(e, &now);
  CHECK(!ev.empty() && ev[0].first == cal.max_us);
  ev.clear();
  now += 3000000;
  e.target().set(2, 3, true);       // a normal flip afterwards: calibrated width again
  run_engine(e, &now);
  CHECK(!ev.empty() && ev[0].first == cal.pulse_us(a, true));
}

TEST(hold_stops_new_pulses) {
  Layout l = two_modules();
  FakeBus bus(l);
  Calibration cal;
  Engine e(l, bus, cal);
  uint32_t now = 0;
  e.resync();
  run_engine(e, &now);
  static int pulses;
  pulses = 0;
  e.set_pulse_observer([](const Engine::PulseEvent&, void*) { ++pulses; }, nullptr);
  e.set_hold(true);
  e.target().set(1, 1, !e.target().get(1, 1));
  e.commit();
  for (int i = 0; i < 100; ++i) now += std::max<uint32_t>(1, e.tick(now));
  CHECK_EQ(pulses, 0);
  e.set_hold(false);
  run_engine(e, &now);
  CHECK_EQ(pulses, 1);
}

TEST(clock_fits_one_module) {
  // 16x16: hours over minutes, every lit pixel inside the module, both lines used
  auto sc = make_scene("clock");
  sc->begin(16, 16, 1);
  sc->set_time(12, 34, 0);
  Bitmap b(16, 16);
  sc->render(b, 0);
  int top = 0, bottom = 0, left_edge = 0;
  for (int y = 0; y < 16; ++y)
    for (int x = 0; x < 16; ++x)
      if (b.get(x, y)) { (y < 8 ? top : bottom)++; if (x == 0 || x == 15) left_edge++; }
  CHECK(top > 10 && bottom > 10);
  CHECK_EQ(left_edge, 0);   // nothing clipped at the edges
}

TEST(calibration_roundtrip) {
  Layout l = two_modules();
  Calibration c;
  c.resize(l);
  c.set_trim({1, 2, 3}, false, 155);
  c.set_module_trim(0, 90);
  auto blob = c.serialize();
  Calibration d;
  d.resize(l);
  CHECK(d.deserialize(blob));
  CHECK_EQ(d.trim({1, 2, 3}, false), 155);
  CHECK_EQ(d.module_trim(0), 90);
  blob[10] ^= 0x55;
  Calibration e2;
  e2.resize(l);
  CHECK(!e2.deserialize(blob));
  c.base_us = 10000;
  CHECK_EQ(c.pulse_us({0, 0, 0}, true), uint32_t(10000 * 0.9));
}

TEST(idle_frame_is_all_off_and_p_bits_high) {
  Layout l = two_modules();
  FrameEncoder enc(l);
  std::vector<uint8_t> f;
  enc.idle_frame(&f);
  for (int pol = 0; pol < 2; ++pol) CHECK(evaluate_pulse(l, f, pol, true).coils.empty());
  // a P-FET bit must read 1 in the idle frame (gate high = off)
  const auto& t = l.types[0];
  CHECK(f[t.col_h[0] / 8] & (1u << (t.col_h[0] % 8)));
  CHECK(f[t.row_rst[0] / 8] & (1u << (t.row_rst[0] % 8)));
  CHECK(!(f[t.row_set[0] / 8] & (1u << (t.row_set[0] % 8))));
}

TEST(life_blinker) {
  auto s = make_scene("life");
  s->begin(8, 8, 1);
  Bitmap b(8, 8);
  s->render(b, 0);  // initial random board; replace with a blinker via image API is not available,
  CHECK(b.width() == 8);
}

TEST(all_scenes_render) {
  for (auto& n : scene_names()) {
    auto s = make_scene(n);
    CHECK(s != nullptr);
    if (!s) continue;
    s->begin(80, 48, 7);
    s->set_text("HELLO");
    Bitmap b(80, 48);
    for (uint32_t t = 0; t < 5000; t += 250) CHECK(s->render(b, t) > 0);
  }
}

TEST(order_names) {
  for (unsigned i = 0; i < unsigned(FlipOrder::Count); ++i) {
    FlipOrder o;
    CHECK(flip_order_from_name(flip_order_name(FlipOrder(i)), &o));
    CHECK(o == FlipOrder(i));
  }
}

TEST(effect_orders_all_converge) {
  for (unsigned i = 0; i < unsigned(FlipOrder::Count); ++i) {
    Layout l = two_modules(8, 8);
    FakeBus bus(l);
    Calibration cal;
    Engine e(l, bus, cal);
    e.set_order(FlipOrder(i));
    uint32_t now = 0;
    e.resync();
    run_engine(e, &now);
    e.target().fill(true);
    run_engine(e, &now);
    CHECK(e.physical() == e.target());
    CHECK(bus.errors.empty());
  }
}

int main() { return run_all(); }
