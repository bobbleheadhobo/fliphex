// flipflaps/bitmap.h - 1-bit image used for targets, physical state and masks.
#pragma once
#include <cstdint>
#include <cstring>
#include <vector>

namespace flipflaps {

class Bitmap {
 public:
  Bitmap() = default;
  Bitmap(uint16_t w, uint16_t h) { resize(w, h); }
  void resize(uint16_t w, uint16_t h) {
    w_ = w;
    h_ = h;
    stride_ = (w + 7) / 8;
    bits_.assign(size_t(stride_) * h, 0);
  }
  uint16_t width() const { return w_; }
  uint16_t height() const { return h_; }
  bool get(int x, int y) const {
    if (x < 0 || y < 0 || x >= w_ || y >= h_) return false;
    return bits_[size_t(y) * stride_ + (x >> 3)] & (0x80 >> (x & 7));
  }
  void set(int x, int y, bool v) {
    if (x < 0 || y < 0 || x >= w_ || y >= h_) return;
    uint8_t& b = bits_[size_t(y) * stride_ + (x >> 3)];
    const uint8_t m = 0x80 >> (x & 7);
    b = v ? (b | m) : (b & ~m);
  }
  void toggle(int x, int y) { set(x, y, !get(x, y)); }
  void fill(bool v) { std::memset(bits_.data(), v ? 0xFF : 0x00, bits_.size()); mask_tail(); }
  void clear() { fill(false); }
  size_t count() const {
    size_t n = 0;
    for (int y = 0; y < h_; ++y)
      for (int x = 0; x < w_; ++x) n += get(x, y);
    return n;
  }
  bool operator==(const Bitmap& o) const { return w_ == o.w_ && h_ == o.h_ && bits_ == o.bits_; }
  bool operator!=(const Bitmap& o) const { return !(*this == o); }
  const std::vector<uint8_t>& raw() const { return bits_; }
  std::vector<uint8_t>& raw() { return bits_; }
  uint16_t stride() const { return stride_; }

 private:
  void mask_tail() {
    if (w_ % 8 == 0) return;
    const uint8_t keep = uint8_t(0xFF << (8 - (w_ % 8)));
    for (int y = 0; y < h_; ++y) bits_[size_t(y) * stride_ + stride_ - 1] &= keep;
  }
  uint16_t w_ = 0, h_ = 0, stride_ = 0;
  std::vector<uint8_t> bits_;
};

}  // namespace flipflaps
