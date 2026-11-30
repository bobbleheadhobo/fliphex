// flipflaps/canvas.h - minimal drawing on a Bitmap (lines, boxes, circles,
// 5x7 text) so scenes and the host simulator share the same code.
#pragma once
#include <cstdint>
#include <string>

#include "ffl_bitmap.h"

namespace flipflaps {

class Canvas {
 public:
  explicit Canvas(Bitmap& b) : b_(b) {}
  void pixel(int x, int y, bool on = true) { b_.set(x, y, on); }
  void line(int x0, int y0, int x1, int y1, bool on = true);
  void rect(int x, int y, int w, int h, bool on = true, bool filled = false);
  void circle(int cx, int cy, int r, bool on = true, bool filled = false);
  // returns width in pixels; font is 5x7 in a 6x8 cell
  int text(int x, int y, const std::string& s, bool on = true, int scale = 1);
  static int text_width(const std::string& s, int scale = 1) { return int(s.size()) * 6 * scale; }
  Bitmap& bitmap() { return b_; }

 private:
  Bitmap& b_;
};

const uint8_t* glyph5x7(char c);  // 5 column bytes, bit0 = top row

}  // namespace flipflaps
