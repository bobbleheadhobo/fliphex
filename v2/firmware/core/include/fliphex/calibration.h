// fliphex/calibration.h - pulse widths: global default x supply compensation
// x per-module trim x per-pixel trim (separately for SET and RESET).
#pragma once
#include <cstdint>
#include <vector>

#include "fliphex/layout.h"

namespace fliphex {

class Calibration {
 public:
  // per-pixel trims are stored as percent of the base width (100 = 1.0x)
  void resize(const Layout& l);
  uint32_t pulse_us(const PixelAddr& a, bool set_polarity) const;
  uint8_t trim(const PixelAddr& a, bool set_polarity) const;
  void set_trim(const PixelAddr& a, bool set_polarity, uint8_t percent);
  void set_module_trim(uint16_t module, uint8_t percent);
  uint8_t module_trim(uint16_t module) const { return module < module_trim_.size() ? module_trim_[module] : 100; }

  // Supply compensation: measured volts vs. the volts the widths were tuned at.
  // width *= (nominal / measured) ^ exponent   (exponent ~1, MEASURE it)
  void set_supply(float nominal_v, float measured_v, float exponent = 1.0f);

  uint32_t base_us = 16000;     // starting point from simulation; calibrate!
  uint32_t min_us = 1000;
  uint32_t max_us = 60000;      // keep below the hardware limiter (~70 ms)

  // blob: "FHC1" | n_modules | per module: trim, rows, cols, rows*cols*2 bytes | crc16
  std::vector<uint8_t> serialize() const;
  bool deserialize(const std::vector<uint8_t>& blob);

 private:
  size_t index(const PixelAddr& a) const;
  std::vector<uint8_t> module_trim_;
  std::vector<size_t> module_base_;
  std::vector<uint8_t> dims_;     // rows, cols per module
  std::vector<uint8_t> trims_;    // 2 per pixel: set, reset
  float supply_factor_ = 1.0f;
};

uint16_t crc16(const uint8_t* d, size_t n);

}  // namespace fliphex
