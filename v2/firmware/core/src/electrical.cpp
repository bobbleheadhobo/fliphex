#include "fliphex/electrical.h"

#include <deque>

namespace fliphex {

namespace {
enum Drive : uint8_t { Z = 0, H = 1, L = 2, SHORT = 3 };

bool raw_bit(const std::vector<uint8_t>& f, size_t off, uint16_t b) {
  return f[off + b / 8] & (1u << (b % 8));
}
const ModuleType* g_t = nullptr;  // set per module below
// switch state = bit XOR active-low
bool bit(const std::vector<uint8_t>& f, size_t off, uint16_t b) {
  bool v = raw_bit(f, off, b);
  if (g_t)
    for (uint16_t al : g_t->active_low)
      if (al == b) return !v;
  return v;
}
}  // namespace

PulseResult evaluate_pulse(const Layout& layout, const std::vector<uint8_t>& frame,
                           bool polarity_set, bool pulse_on) {
  PulseResult res;
  if (!pulse_on) return res;
  for (size_t mi = 0; mi < layout.modules.size(); ++mi) {
    const auto& t = layout.types[layout.modules[mi].type];
    const size_t off = layout.frame_offset(uint16_t(mi));
    const int R = t.rows, C = t.cols;
    g_t = &t;
    bool any = false;  // fast path: an idle module cannot conduct
    for (uint16_t b = 0; b < t.frame_bytes * 8 && !any; ++b) any |= bit(frame, off, b);
    if (!any) continue;
    // hardware: only the group selected by POL has its /OE asserted
    std::vector<uint8_t> col(C, Z), set(R, Z), rst(R, Z);
    for (int c = 0; c < C; ++c) {
      bool h = polarity_set && bit(frame, off, t.col_h[c]);
      bool l = !polarity_set && bit(frame, off, t.col_l[c]);
      col[c] = h && l ? SHORT : h ? H : l ? L : Z;
      if (col[c] == SHORT) res.errors.push_back("module " + std::to_string(mi) + " col " + std::to_string(c) + " shoot-through");
    }
    for (int r = 0; r < R; ++r) {
      set[r] = (polarity_set && bit(frame, off, t.row_set[r])) ? L : Z;
      rst[r] = (!polarity_set && bit(frame, off, t.row_rst[r])) ? H : Z;
    }
    // graph: nodes 0..C-1 col, C..C+R-1 set, C+R..C+2R-1 rst, then pixel nodes
    const int NC = 0, NS = C, NR = C + R, NP = C + 2 * R, N = NP + R * C;
    std::vector<uint8_t> drive(N, Z);
    for (int c = 0; c < C; ++c) drive[NC + c] = col[c];
    for (int r = 0; r < R; ++r) { drive[NS + r] = set[r]; drive[NR + r] = rst[r]; }
    // adjacency (directed). coil: both ways. D_set: pix -> set. D_rst: rst -> pix
    std::vector<std::vector<int>> fwd(N), bwd(N);
    auto edge = [&](int a, int b) { fwd[a].push_back(b); bwd[b].push_back(a); };
    for (int r = 0; r < R; ++r)
      for (int c = 0; c < C; ++c) {
        const int p = NP + r * C + c;
        edge(NC + c, p);
        edge(p, NC + c);
        edge(p, NS + r);
        edge(NR + r, p);
      }
    auto bfs = [&](uint8_t from, uint8_t blocked, const std::vector<std::vector<int>>& adj) {
      std::vector<uint8_t> seen(N, 0);
      std::deque<int> q;
      for (int i = 0; i < N; ++i)
        if (drive[i] == from) { seen[i] = 1; q.push_back(i); }
      while (!q.empty()) {
        int u = q.front(); q.pop_front();
        if (drive[u] == blocked) continue;   // current ends at the opposite rail
        for (int v : adj[u]) {
          if (seen[v] || drive[v] == from) continue;
          seen[v] = 1;
          q.push_back(v);
        }
      }
      return seen;
    };
    auto F = bfs(H, L, fwd);   // reachable from a high line
    auto B = bfs(L, H, bwd);   // can reach a low line
    for (int r = 0; r < R; ++r)
      for (int c = 0; c < C; ++c) {
        const int p = NP + r * C + c;
        const bool set_dir = F[NC + c] && B[p] && drive[NC + c] != L && drive[p] != H;
        const bool rst_dir = F[p] && B[NC + c] && drive[NC + c] != H;
        if (!set_dir && !rst_dir) continue;
        CoilCurrent cc;
        cc.addr = PixelAddr{uint16_t(mi), uint8_t(r), uint8_t(c)};
        cc.set_direction = set_dir;
        cc.direct = set_dir ? (col[c] == H && set[r] == L) : (col[c] == L && rst[r] == H);
        if (set_dir && rst_dir) res.errors.push_back("coil driven both ways");
        if (!cc.direct)
          res.errors.push_back("sneak path through module " + std::to_string(mi) + " r" +
                               std::to_string(r) + " c" + std::to_string(c));
        res.coils.push_back(cc);
      }
  }
  return res;
}

}  // namespace fliphex
