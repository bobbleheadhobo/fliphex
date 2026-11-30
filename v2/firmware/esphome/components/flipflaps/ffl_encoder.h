// flipflaps/encoder.h - turn "these coils, this polarity" into chain bytes.
#pragma once
#include <cstdint>
#include <vector>

#include "ffl_layout.h"

namespace flipflaps {

// One pulse = one polarity for the whole chain. Within one module all active
// coils must share a row (row lines carry the summed current; columns are
// shared by every row so two rows + two columns would also hit the two
// "diagonal" coils).
struct ActiveCoil {
  PixelAddr addr;
};

class FrameEncoder {
 public:
  explicit FrameEncoder(const Layout& l) : layout_(l) {}
  // Fills `out` (layout.chain_bytes() bytes). Returns false and leaves `out`
  // all-zero if the request breaks the one-row-per-module rule.
  bool encode(bool set_polarity, const std::vector<ActiveCoil>& coils, std::vector<uint8_t>* out) const;
  // Frame with every switch off (active-low bits = 1).
  void idle_frame(std::vector<uint8_t>* out) const;
  static void set_bit(std::vector<uint8_t>* frame, size_t module_offset, uint16_t bit) {
    (*frame)[module_offset + bit / 8] |= uint8_t(1u << (bit % 8));
  }
  static void clear_bit(std::vector<uint8_t>* frame, size_t module_offset, uint16_t bit) {
    (*frame)[module_offset + bit / 8] &= uint8_t(~(1u << (bit % 8)));
  }

 private:
  const Layout& layout_;
};

}  // namespace flipflaps
