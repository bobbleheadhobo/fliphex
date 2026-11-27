#include "fliphex/encoder.h"

namespace fliphex {

bool FrameEncoder::encode(bool set_polarity, const std::vector<ActiveCoil>& coils,
                          std::vector<uint8_t>* out) const {
  out->assign(layout_.chain_bytes(), 0);
  std::vector<int> row_of(layout_.modules.size(), -1);
  for (const auto& c : coils) {
    const auto& a = c.addr;
    if (a.module >= layout_.modules.size()) { out->assign(layout_.chain_bytes(), 0); return false; }
    int& r = row_of[a.module];
    if (r >= 0 && r != a.row) { out->assign(layout_.chain_bytes(), 0); return false; }
    r = a.row;
    const auto& t = layout_.types[layout_.modules[a.module].type];
    if (a.row >= t.rows || a.col >= t.cols) { out->assign(layout_.chain_bytes(), 0); return false; }
    const size_t off = layout_.frame_offset(a.module);
    if (set_polarity) {
      set_bit(out, off, t.col_h[a.col]);
      set_bit(out, off, t.row_set[a.row]);
    } else {
      set_bit(out, off, t.col_l[a.col]);
      set_bit(out, off, t.row_rst[a.row]);
    }
  }
  return true;
}

}  // namespace fliphex
