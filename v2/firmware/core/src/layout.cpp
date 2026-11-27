#include "fliphex/layout.h"

#include <algorithm>

namespace fliphex {

ModuleType module_type_fliphex(uint8_t rows, uint8_t cols) {
  // Two driver groups, each on its own 74HC595s (separate /OE per group).
  // Columns and rows get separate registers so row registers can sit next
  // to the row drivers on the PCB:
  //   SET group  : COL_H[0..C-1] in regs [0, cr), ROW_SET[0..R-1] in [cr, cr+rr)
  //   RESET group: COL_L in [g, g+cr), ROW_RST in [g+cr, g+cr+rr), g = cr+rr
  // frame bit b -> register b/8 (0 = nearest DATA in), output Q(b%8).
  // MUST match electronics/gen/circuit.py shift_bits().
  ModuleType t;
  t.name = "fliphex" + std::to_string(rows) + "x" + std::to_string(cols);
  t.rows = rows;
  t.cols = cols;
  const uint16_t cr = uint16_t((cols + 7) / 8), rr = uint16_t((rows + 7) / 8);
  const uint16_t g = uint16_t(cr + rr);
  t.frame_bytes = uint16_t(2 * g);
  for (uint8_t c = 0; c < cols; ++c) {
    t.col_h.push_back(c);
    t.col_l.push_back(uint16_t(g * 8 + c));
  }
  for (uint8_t r = 0; r < rows; ++r) {
    t.row_set.push_back(uint16_t(cr * 8 + r));
    t.row_rst.push_back(uint16_t((g + cr) * 8 + r));
  }
  t.active_low = t.col_h;
  t.active_low.insert(t.active_low.end(), t.row_rst.begin(), t.row_rst.end());
  return t;
}

void Layout::rebuild() {
  offsets_.clear();
  size_t off = 0;
  int maxx = 0, maxy = 0;
  for (const auto& m : modules) {
    offsets_.push_back(off);
    const auto& t = types[m.type];
    off += t.frame_bytes;
    maxx = std::max(maxx, m.x + int(t.cols));
    maxy = std::max(maxy, m.y + int(t.rows));
  }
  chain_bytes_ = off;
  width_ = uint16_t(std::max(0, maxx));
  height_ = uint16_t(std::max(0, maxy));
  lookup_.assign(size_t(width_) * height_, -1);
  for (size_t i = 0; i < modules.size(); ++i) {
    const auto& m = modules[i];
    const auto& t = types[m.type];
    for (int r = 0; r < t.rows; ++r)
      for (int c = 0; c < t.cols; ++c) {
        PixelAddr a{uint16_t(i), uint8_t(r), uint8_t(c)};
        int x, y;
        wall_xy(a, &x, &y);
        if (x < 0 || y < 0 || x >= width_ || y >= height_) continue;
        lookup_[size_t(y) * width_ + x] = int32_t((i << 16) | (r << 8) | c);
      }
  }
}

void Layout::wall_xy(const PixelAddr& a, int* x, int* y) const {
  const auto& m = modules[a.module];
  const auto& t = types[m.type];
  if (m.rotation == 2) {
    *x = m.x + (t.cols - 1 - a.col);
    *y = m.y + (t.rows - 1 - a.row);
  } else {
    *x = m.x + a.col;
    *y = m.y + a.row;
  }
}

bool Layout::locate(int x, int y, PixelAddr* out) const {
  if (x < 0 || y < 0 || x >= width_ || y >= height_) return false;
  const int32_t v = lookup_[size_t(y) * width_ + x];
  if (v < 0) return false;
  out->module = uint16_t(v >> 16);
  out->row = uint8_t((v >> 8) & 0xFF);
  out->col = uint8_t(v & 0xFF);
  return true;
}

std::string Layout::validate() const {
  if (modules.empty()) return "no modules";
  std::vector<int> owner(size_t(width_) * height_, -1);
  for (size_t i = 0; i < modules.size(); ++i) {
    const auto& m = modules[i];
    if (m.type >= types.size()) return "module " + std::to_string(i) + ": unknown type";
    if (m.x < 0 || m.y < 0) return "module " + std::to_string(i) + ": negative position";
    if (m.rotation != 0 && m.rotation != 2) return "module " + std::to_string(i) + ": rotation must be 0 or 2";
    const auto& t = types[m.type];
    for (int r = 0; r < t.rows; ++r)
      for (int c = 0; c < t.cols; ++c) {
        int x, y;
        wall_xy(PixelAddr{uint16_t(i), uint8_t(r), uint8_t(c)}, &x, &y);
        int& o = owner[size_t(y) * width_ + x];
        if (o >= 0) return "modules " + std::to_string(o) + " and " + std::to_string(i) + " overlap";
        o = int(i);
      }
  }
  return "";
}

}  // namespace fliphex
