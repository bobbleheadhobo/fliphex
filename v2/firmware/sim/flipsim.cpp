// flipsim - runs the real firmware core (engine, scenes, encoder) on a PC
// against a virtual panel. Every pulse is decoded by the electrical model,
// so the simulator also proves the drive bits are right.
//
// Output: JSON lines on stdout (layout, pulse, stats). Input: commands on
// stdin, one per line:
//   scene <name> | order <name> | text <msg> | pixel <x> <y> <0|1> |
//   resync | parallel <n> | width <us> | quit
//
// Usage: flipsim [--grid 5x3] [--module 16x16] [--scene life] [--speed 1]
//                [--seconds N] [--realtime 0|1]
#include <atomic>
#include <cstdlib>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <mutex>
#include <sstream>
#include <string>
#include <thread>

#include "fliphex/electrical.h"
#include "fliphex/engine.h"
#include "fliphex/scenes.h"

using namespace fliphex;

struct VirtualPanel : DriveBus {
  explicit VirtualPanel(const Layout& l) : layout(l) { regs.assign(l.chain_bytes(), 0); latched = regs; }
  void shift(const uint8_t* b, size_t n) override {
    if (regs.size() != n) regs.assign(n, 0);
    for (size_t i = n; i-- > 0;)
      for (int bit = 7; bit >= 0; --bit) {
        const int v = (b[i] >> bit) & 1;
        for (size_t k = regs.size(); k-- > 0;) {
          const int carry = k ? (regs[k - 1] >> 7) & 1 : v;
          regs[k] = uint8_t((regs[k] << 1) | carry);
        }
      }
  }
  void latch() override { latched = regs; changed(); }
  void set_polarity(bool s) override { pol = s; changed(); }
  void set_pulse(bool on) override { pulse = on; changed(); }
  void changed() {
    auto r = evaluate_pulse(layout, latched, pol, pulse);
    errors += r.errors.size();
    for (auto& e : r.errors) std::fprintf(stderr, "ELECTRICAL ERROR: %s\n", e.c_str());
    current = r;
  }
  const Layout& layout;
  std::vector<uint8_t> regs, latched;
  bool pol = true, pulse = false;
  size_t errors = 0;
  PulseResult current;
};

static std::mutex g_mu;
static std::vector<std::string> g_cmds;
static std::atomic<bool> g_quit{false};

int main(int argc, char** argv) {
  int gx = 5, gy = 3, mr = 16, mc = 16;
  std::string scene = "life";
  double speed = 1.0, seconds = 0;
  bool realtime = true;
  for (int i = 1; i < argc; ++i) {
    std::string a = argv[i];
    auto next = [&]() { return i + 1 < argc ? std::string(argv[++i]) : std::string(); };
    if (a == "--grid") std::sscanf(next().c_str(), "%dx%d", &gx, &gy);
    else if (a == "--module") std::sscanf(next().c_str(), "%dx%d", &mr, &mc);
    else if (a == "--scene") scene = next();
    else if (a == "--speed") speed = std::atof(next().c_str());
    else if (a == "--seconds") seconds = std::atof(next().c_str());
    else if (a == "--realtime") realtime = next() != "0";
  }
  Layout layout;
  layout.add_type(module_type_fliphex(uint8_t(mr), uint8_t(mc)));
  // serpentine chain order, as cabled on the wall (see docs/assembly)
  for (int y = 0; y < gy; ++y)
    for (int k = 0; k < gx; ++k) {
      const int x = (y % 2 == 0) ? k : gx - 1 - k;
      layout.add_module({0, int16_t(x * mc), int16_t(y * mr), 0});
    }
  VirtualPanel panel(layout);
  Calibration cal;
  EngineConfig cfg;
  Engine engine(layout, panel, cal, cfg);
  Player player(engine);

  std::printf("{\"type\":\"layout\",\"w\":%d,\"h\":%d,\"module_rows\":%d,\"module_cols\":%d,\"grid\":[%d,%d],\"scenes\":[",
              layout.width(), layout.height(), mr, mc, gx, gy);
  auto names = scene_names();
  for (size_t i = 0; i < names.size(); ++i) std::printf("%s\"%s\"", i ? "," : "", names[i].c_str());
  std::printf("],\"orders\":[");
  for (unsigned i = 0; i < unsigned(FlipOrder::Count); ++i) std::printf("%s\"%s\"", i ? "," : "", flip_order_name(FlipOrder(i)));
  std::printf("]}\n");
  std::fflush(stdout);

  struct Ctx { const Layout* l; double t_scale; } ctx{&layout, 1.0};
  engine.set_pulse_observer(
      [](const Engine::PulseEvent& ev, void* p) {
        auto* c = static_cast<Ctx*>(p);
        std::printf("{\"type\":\"pulse\",\"t\":%u,\"on\":%d,\"px\":[", ev.t_us / 1000, ev.set_polarity ? 1 : 0);
        for (size_t i = 0; i < ev.coils.size(); ++i) {
          int x, y;
          c->l->wall_xy(ev.coils[i].first, &x, &y);
          std::printf("%s[%d,%d,%u]", i ? "," : "", x, y, ev.coils[i].second / 1000);
        }
        std::printf("]}\n");
      },
      &ctx);

  std::thread reader([] {
    std::string line;
    while (std::getline(std::cin, line)) {
      std::lock_guard<std::mutex> g(g_mu);
      g_cmds.push_back(line);
    }
  });
  reader.detach();

  uint64_t sim_us = 0;
  auto wall0 = std::chrono::steady_clock::now();
  engine.resync();
  player.play(make_scene(scene), 0);
  uint64_t next_stats = 0;
  uint64_t last_flips = 0;
  while (!g_quit) {
    {
      std::lock_guard<std::mutex> g(g_mu);
      for (auto& c : g_cmds) {
        std::istringstream is(c);
        std::string cmd;
        is >> cmd;
        if (cmd == "scene") {
          std::string n; is >> n;
          if (auto s = make_scene(n)) player.play(std::move(s), uint32_t(sim_us / 1000));
        } else if (cmd == "order") {
          std::string n; is >> n;
          FlipOrder o;
          if (flip_order_from_name(n, &o)) { player.follow_scene_order = false; engine.set_order(o); }
          else if (n == "auto") player.follow_scene_order = true;
        } else if (cmd == "text") {
          std::string rest; std::getline(is, rest);
          if (!rest.empty() && rest[0] == ' ') rest.erase(0, 1);
          if (player.scene()) player.scene()->set_text(rest);
        } else if (cmd == "pixel") {
          int x, y, v; is >> x >> y >> v;
          player.stop();
          engine.target().set(x, y, v);
          engine.commit();
        } else if (cmd == "resync") {
          engine.resync();
        } else if (cmd == "parallel") {
          int n; is >> n; engine.config().max_parallel = uint16_t(std::max(1, n));
        } else if (cmd == "width") {
          int us; is >> us; cal.base_us = uint32_t(std::max(1000, us));
        } else if (cmd == "quit") {
          g_quit = true;
        }
      }
      g_cmds.clear();
    }
    player.update(uint32_t(sim_us / 1000));
    uint32_t wait = engine.tick(uint32_t(sim_us));
    if (wait == 0) wait = 1;
    if (wait > 20000) wait = 20000;
    sim_us += wait;
    if (sim_us >= next_stats) {
      const auto& st = engine.stats();
      std::printf("{\"type\":\"stats\",\"t\":%llu,\"flips\":%llu,\"pulses\":%llu,\"energy_j\":%.3f,\"pending\":%u,\"flips_per_s\":%llu,\"errors\":%zu,\"scene\":\"%s\",\"order\":\"%s\"}\n",
                  (unsigned long long)(sim_us / 1000), (unsigned long long)st.flips, (unsigned long long)st.pulses,
                  st.energy_j, st.pending, (unsigned long long)(st.flips - last_flips), panel.errors,
                  player.scene() ? player.scene()->name() : "manual", flip_order_name(engine.order()));
      last_flips = st.flips;
      next_stats = sim_us + 1000000;
    }
    std::fflush(stdout);
    if (seconds > 0 && sim_us > seconds * 1e6) break;
    if (realtime) {
      auto target = wall0 + std::chrono::microseconds(uint64_t(sim_us / speed));
      std::this_thread::sleep_until(target);
    }
  }
  std::fflush(stdout);
  std::_Exit(panel.errors ? 2 : 0);  // don't wait for the stdin reader thread
}
