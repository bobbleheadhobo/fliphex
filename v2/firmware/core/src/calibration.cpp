#include "fliphex/calibration.h"

#include <algorithm>
#include <cmath>

namespace fliphex {

uint16_t crc16(const uint8_t* d, size_t n) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < n; ++i) {
    crc ^= uint16_t(d[i]) << 8;
    for (int b = 0; b < 8; ++b) crc = (crc & 0x8000) ? uint16_t((crc << 1) ^ 0x1021) : uint16_t(crc << 1);
  }
  return crc;
}

void Calibration::resize(const Layout& l) {
  module_trim_.assign(l.modules.size(), 100);
  module_base_.clear();
  dims_.clear();
  size_t n = 0;
  for (const auto& m : l.modules) {
    const auto& t = l.types[m.type];
    module_base_.push_back(n);
    dims_.push_back(t.rows);
    dims_.push_back(t.cols);
    n += size_t(t.rows) * t.cols;
  }
  trims_.assign(n * 2, 100);
}

size_t Calibration::index(const PixelAddr& a) const {
  return (module_base_[a.module] + size_t(a.row) * dims_[a.module * 2 + 1] + a.col) * 2;
}

uint8_t Calibration::trim(const PixelAddr& a, bool set) const {
  if (a.module >= module_base_.size()) return 100;
  return trims_[index(a) + (set ? 0 : 1)];
}

void Calibration::set_trim(const PixelAddr& a, bool set, uint8_t percent) {
  if (a.module >= module_base_.size()) return;
  trims_[index(a) + (set ? 0 : 1)] = std::max<uint8_t>(10, percent);
}

void Calibration::set_module_trim(uint16_t module, uint8_t percent) {
  if (module < module_trim_.size()) module_trim_[module] = std::max<uint8_t>(10, percent);
}

void Calibration::set_supply(float nominal_v, float measured_v, float exponent) {
  if (measured_v < 1.0f || nominal_v < 1.0f) { supply_factor_ = 1.0f; return; }
  supply_factor_ = std::pow(nominal_v / measured_v, exponent);
  supply_factor_ = std::min(2.0f, std::max(0.5f, supply_factor_));
}

uint32_t Calibration::pulse_us(const PixelAddr& a, bool set) const {
  double w = double(base_us) * supply_factor_ * module_trim(a.module) / 100.0 * trim(a, set) / 100.0;
  return uint32_t(std::min<double>(max_us, std::max<double>(min_us, w)));
}

std::vector<uint8_t> Calibration::serialize() const {
  std::vector<uint8_t> b = {'F', 'H', 'C', '1'};
  const uint16_t n = uint16_t(module_trim_.size());
  b.push_back(uint8_t(n & 0xFF));
  b.push_back(uint8_t(n >> 8));
  for (uint16_t m = 0; m < n; ++m) {
    b.push_back(module_trim_[m]);
    b.push_back(dims_[m * 2]);
    b.push_back(dims_[m * 2 + 1]);
    const size_t cnt = size_t(dims_[m * 2]) * dims_[m * 2 + 1] * 2;
    b.insert(b.end(), trims_.begin() + long(module_base_[m] * 2), trims_.begin() + long(module_base_[m] * 2 + cnt));
  }
  const uint16_t c = crc16(b.data(), b.size());
  b.push_back(uint8_t(c & 0xFF));
  b.push_back(uint8_t(c >> 8));
  return b;
}

bool Calibration::deserialize(const std::vector<uint8_t>& b) {
  if (b.size() < 8 || b[0] != 'F' || b[1] != 'H' || b[2] != 'C' || b[3] != '1') return false;
  const uint16_t c = uint16_t(b[b.size() - 2] | (b[b.size() - 1] << 8));
  if (crc16(b.data(), b.size() - 2) != c) return false;
  const uint16_t n = uint16_t(b[4] | (b[5] << 8));
  size_t p = 6;
  // Only apply to modules whose dimensions match the current layout; the
  // rest keep defaults (a module added later starts uncalibrated).
  for (uint16_t m = 0; m < n; ++m) {
    if (p + 3 > b.size() - 2) return false;
    const uint8_t trim = b[p], rows = b[p + 1], cols = b[p + 2];
    p += 3;
    const size_t cnt = size_t(rows) * cols * 2;
    if (p + cnt > b.size() - 2) return false;
    if (m < module_trim_.size() && dims_[m * 2] == rows && dims_[m * 2 + 1] == cols) {
      module_trim_[m] = trim;
      std::copy(b.begin() + long(p), b.begin() + long(p + cnt), trims_.begin() + long(module_base_[m] * 2));
    }
    p += cnt;
  }
  return true;
}

}  // namespace fliphex
