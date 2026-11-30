// wasm_sim - the simulator's engine for the browser (WebAssembly). The same firmware
// core as flipsim.cpp (engine, scenes, effects) on a virtual panel checked by the
// electrical model; the page drives the clock instead of a thread.
//
// Exports (C ABI):
//   sim_init(grid_x, grid_y, module_rows, module_cols) -> layout JSON line
//   sim_buffer(n)                                      -> scratch space for a command
//   sim_cmd(line)        scene <name> | order <name> | text <msg> | pixel <x> <y> <0|1> |
//                        resync | parallel <n> | width <us>
//   sim_advance(ms)      run ms of simulated time   -> pulse / stats JSON lines
//
// Build (see sim/build_web.py): zig c++ -target wasm32-wasi -mexec-model=reactor ...
#include <cstdarg>
#include <cstdio>
#include <memory>
#include <sstream>
#include <string>

#include "ffl_electrical.h"
#include "ffl_engine.h"
#include "ffl_scenes.h"
#include "virtual_panel.h"

using namespace flipflaps;

namespace {
struct Sim {
  Layout layout;
  std::unique_ptr<VirtualPanel> panel;
  Calibration cal;
  EngineConfig cfg;
  std::unique_ptr<Engine> engine;
  std::unique_ptr<Player> player;
  uint64_t sim_us = 0, next_stats = 0, last_flips = 0;
};
Sim* g = nullptr;
std::string out, cmd_buf;

void emitf(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
void emitf(const char* fmt, ...) {
  char b[512];
  va_list ap;
  va_start(ap, fmt);
  int n = std::vsnprintf(b, sizeof b, fmt, ap);
  va_end(ap);
  if (n > 0) out.append(b, size_t(n) < sizeof b ? size_t(n) : sizeof b - 1);
}

void on_pulse(const Engine::PulseEvent& ev, void*) {
  emitf("{\"type\":\"pulse\",\"t\":%u,\"on\":%d,\"px\":[", ev.t_us / 1000, ev.set_polarity ? 1 : 0);
  for (size_t i = 0; i < ev.coils.size(); ++i) {
    int x, y;
    g->layout.wall_xy(ev.coils[i].first, &x, &y);
    emitf("%s[%d,%d,%u]", i ? "," : "", x, y, ev.coils[i].second / 1000);
  }
  out += "]}\n";
}
}  // namespace

extern "C" {

__attribute__((export_name("sim_init"))) const char* sim_init(int gx, int gy, int mr, int mc) {
  delete g;
  g = new Sim();
  g->layout.add_type(module_type_flipflaps(uint8_t(mr), uint8_t(mc)));
  for (int y = 0; y < gy; ++y)                    // serpentine chain, as cabled on the wall
    for (int k = 0; k < gx; ++k) {
      const int x = (y % 2 == 0) ? k : gx - 1 - k;
      g->layout.add_module({0, int16_t(x * mc), int16_t(y * mr), 0});
    }
  g->panel.reset(new VirtualPanel(g->layout));
  g->engine.reset(new Engine(g->layout, *g->panel, g->cal, g->cfg));
  g->player.reset(new Player(*g->engine));
  g->engine->set_pulse_observer(on_pulse, nullptr);
  g->engine->resync();
  g->player->play(make_scene("life"), 0);
  out.clear();
  emitf("{\"type\":\"layout\",\"w\":%d,\"h\":%d,\"module_rows\":%d,\"module_cols\":%d,\"grid\":[%d,%d],\"scenes\":[",
        g->layout.width(), g->layout.height(), mr, mc, gx, gy);
  auto names = scene_names();
  for (size_t i = 0; i < names.size(); ++i) emitf("%s\"%s\"", i ? "," : "", names[i].c_str());
  out += "],\"orders\":[";
  for (unsigned i = 0; i < unsigned(FlipOrder::Count); ++i) emitf("%s\"%s\"", i ? "," : "", flip_order_name(FlipOrder(i)));
  out += "]}\n";
  return out.c_str();
}

__attribute__((export_name("sim_buffer"))) char* sim_buffer(int n) {
  cmd_buf.assign(size_t(n) + 1, '\0');
  return &cmd_buf[0];
}

__attribute__((export_name("sim_cmd"))) void sim_cmd(const char* line) {
  if (!g) return;
  std::istringstream is(line);
  std::string cmd;
  is >> cmd;
  const uint32_t now_ms = uint32_t(g->sim_us / 1000);
  if (cmd == "scene") {
    std::string n; is >> n;
    if (auto s = make_scene(n)) g->player->play(std::move(s), now_ms);
  } else if (cmd == "order") {
    std::string n; is >> n;
    FlipOrder o;
    if (flip_order_from_name(n, &o)) { g->player->follow_scene_order = false; g->engine->set_order(o); }
    else if (n == "auto") g->player->follow_scene_order = true;
  } else if (cmd == "text") {
    std::string rest; std::getline(is, rest);
    if (!rest.empty() && rest[0] == ' ') rest.erase(0, 1);
    if (g->player->scene()) g->player->scene()->set_text(rest);
  } else if (cmd == "pixel") {
    int x, y, v; is >> x >> y >> v;
    g->player->stop();
    g->engine->target().set(x, y, v);
    g->engine->commit();
  } else if (cmd == "resync") {
    g->engine->resync();
  } else if (cmd == "parallel") {
    int n; is >> n; g->engine->config().max_parallel = uint16_t(n < 1 ? 1 : n);
  } else if (cmd == "width") {
    int us; is >> us; g->cal.base_us = uint32_t(us < 1000 ? 1000 : us);
  }
}

__attribute__((export_name("sim_advance"))) const char* sim_advance(int ms) {
  out.clear();
  if (!g) return out.c_str();
  const uint64_t end = g->sim_us + uint64_t(ms < 0 ? 0 : ms) * 1000;
  while (g->sim_us < end) {
    g->player->update(uint32_t(g->sim_us / 1000));
    uint32_t wait = g->engine->tick(uint32_t(g->sim_us));
    if (wait == 0) wait = 1;
    if (wait > 20000) wait = 20000;
    g->sim_us += wait;
    if (g->sim_us >= g->next_stats) {
      const auto& st = g->engine->stats();
      emitf("{\"type\":\"stats\",\"t\":%llu,\"flips\":%llu,\"pulses\":%llu,\"energy_j\":%.3f,\"pending\":%u,"
            "\"flips_per_s\":%llu,\"errors\":%zu,\"scene\":\"%s\",\"order\":\"%s\"}\n",
            (unsigned long long)(g->sim_us / 1000), (unsigned long long)st.flips, (unsigned long long)st.pulses,
            st.energy_j, st.pending, (unsigned long long)(st.flips - g->last_flips), g->panel->errors,
            g->player->scene() ? g->player->scene()->name() : "manual", flip_order_name(g->engine->order()));
      g->last_flips = st.flips;
      g->next_stats = g->sim_us + 1000000;
    }
  }
  return out.c_str();
}

}  // extern "C"
