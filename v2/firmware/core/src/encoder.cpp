#include "fliphex/encoder.h"

namespace fliphex {

void FrameEncoder::idle_frame(std::vector<uint8_t>* out) const {
  out->assign(layout_.chain_bytes(), 0);
  for (size_t m = 0; m < layout_.modules.size(); ++m) {
    const auto& t = layout_.types[layout_.modules[m].type];
    for (uint16_t b : t.active_low) set_bit(out, layout_.frame_offset(uint16_t(m)), b);
  }
}

// switch on: active-high bits -> 1, active-low bits -> 0
static void switch_on(std::vector<uint8_t>* f, size_t off, const ModuleType& t, uint16_t bit) {
  for (uint16_t b : t.active_low)
    if (b == bit) { FrameEncoder::clear_bit(f, off, bit); return; }
  FrameEncoder::set_bit(f, off, bit);
}

bool FrameEncoder::encode(bool set_polarity, const std::vector<ActiveCoil>& coils,
                          std::vector<uint8_t>* out) const {
  idle_frame(out);
  std::vector<int> row_of(layout_.modules.size(), -1);
  for (const auto& c : coils) {
    const auto& a = c.addr;
    if (a.module >= layout_.modules.size()) { idle_frame(out); return false; }
    int& r = row_of[a.module];
    if (r >= 0 && r != a.row) { idle_frame(out); return false; }
    r = a.row;
    const auto& t = layout_.types[layout_.modules[a.module].type];
    if (a.row >= t.rows || a.col >= t.cols) { idle_frame(out); return false; }
    const size_t off = layout_.frame_offset(a.module);
    if (set_polarity) {
      switch_on(out, off, t, t.col_h[a.col]);
      switch_on(out, off, t, t.row_set[a.row]);
    } else {
      switch_on(out, off, t, t.col_l[a.col]);
      switch_on(out, off, t, t.row_rst[a.row]);
    }
  }
  return true;
}

}  // namespace fliphex
