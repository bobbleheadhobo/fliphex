// flipflaps/layout.h - how modules are wired in the shift chain and placed on
// the wall. Adding a module = appending one ModulePlacement.
#pragma once
#include <cstdint>
#include <string>
#include <vector>

namespace flipflaps {

// Electrical description of one module board type. Each module has R rows
// and C columns of coils. Every line driver is one bit in the module's shift
// register frame: frame bit b is bit (b % 8) of byte b / 8, which lands on
// output Q(b % 8) of the module's register b / 8 (register 0 is the one
// nearest the module's DATA input).
//   col_h[c]  : column c high-side switch   (SET polarity group)
//   row_set[r]: row r set line low-side      (SET polarity group)
//   col_l[c]  : column c low-side switch     (RESET polarity group)
//   row_rst[r]: row r reset line high-side   (RESET polarity group)
struct ModuleType {
  std::string name;
  uint8_t rows = 0, cols = 0;
  uint16_t frame_bytes = 0;  // number of 74HC595s on the module
  std::vector<uint16_t> col_h, col_l, row_set, row_rst;
  // Bits whose switch is ON when the bit is 0 (P-FET gates driven directly by
  // a 74HC595 output: COL_H and ROW_RST on the flipflaps board). The encoder
  // writes 1 to these bits for every switch that must stay off.
  std::vector<uint16_t> active_low;
  // electrical defaults for the coil (used by the power budget)
  float coil_ohms = 5.5f;
};

// The FlipFlaps board of any size (v2/electronics). The bit map must match the
// PCB generator (electronics/gen/circuit.py: shift_bits()); tools/check_bitmap.py
// checks it.
ModuleType module_type_flipflaps(uint8_t rows, uint8_t cols);

struct ModulePlacement {
  uint16_t type = 0;        // index into Layout::types
  int16_t x = 0, y = 0;     // wall pixel coordinate of the module's (row0,col0)
  uint8_t rotation = 0;     // 0 = upright, 2 = rotated 180 degrees
};

struct PixelAddr {
  uint16_t module = 0;
  uint8_t row = 0, col = 0;
};

class Layout {
 public:
  uint16_t add_type(const ModuleType& t) { types.push_back(t); return uint16_t(types.size() - 1); }
  // Append a module at the END of the shift chain.
  void add_module(const ModulePlacement& p) { modules.push_back(p); rebuild(); }
  void clear_modules() { modules.clear(); rebuild(); }

  uint16_t width() const { return width_; }
  uint16_t height() const { return height_; }
  size_t chain_bytes() const { return chain_bytes_; }
  size_t frame_offset(uint16_t module) const { return offsets_[module]; }

  // wall pixel -> module address; false if no module covers it
  bool locate(int x, int y, PixelAddr* out) const;
  // module address -> wall pixel
  void wall_xy(const PixelAddr& a, int* x, int* y) const;
  // validation: overlapping modules, empty layout... returns "" if ok
  std::string validate() const;

  std::vector<ModuleType> types;
  std::vector<ModulePlacement> modules;

 private:
  void rebuild();
  uint16_t width_ = 0, height_ = 0;
  size_t chain_bytes_ = 0;
  std::vector<size_t> offsets_;
  std::vector<int32_t> lookup_;  // width*height -> packed module/row/col or -1
};

}  // namespace flipflaps
