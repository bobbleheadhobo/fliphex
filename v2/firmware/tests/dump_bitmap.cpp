// Prints module_type_flipflaps() bit maps as JSON so electronics/gen can verify
// the PCB wiring matches the firmware (tools/check_bitmap.py).
#include <cstdio>
#include "ffl_layout.h"
static void arr(const char* n, const std::vector<uint16_t>& v, bool last = false) {
  std::printf("\"%s\":[", n);
  for (size_t i = 0; i < v.size(); ++i) std::printf("%s%u", i ? "," : "", v[i]);
  std::printf("]%s", last ? "" : ",");
}
int main() {
  const int sizes[][2] = {{4, 4}, {8, 8}, {16, 16}, {12, 20}};
  std::printf("[");
  for (int k = 0; k < 4; ++k) {
    auto t = flipflaps::module_type_flipflaps(uint8_t(sizes[k][0]), uint8_t(sizes[k][1]));
    std::printf("%s{\"rows\":%d,\"cols\":%d,\"frame_bytes\":%u,", k ? "," : "", sizes[k][0], sizes[k][1], t.frame_bytes);
    arr("col_h", t.col_h); arr("row_set", t.row_set); arr("col_l", t.col_l); arr("row_rst", t.row_rst); arr("active_low", t.active_low, true);
    std::printf("}");
  }
  std::printf("]\n");
}
