// A bit-accurate 74HC595 chain + POL/PULSE pins, checked against the
// electrical model on every pulse.
#pragma once
#include <vector>

#include "ffl_electrical.h"
#include "ffl_hal.h"

struct FakeBus : flipflaps::DriveBus {
  explicit FakeBus(const flipflaps::Layout& l) : layout(l) { regs.assign(l.chain_bytes(), 0); out = regs; }
  void shift(const uint8_t* b, size_t n) override {
    // reference implementation of the contract: farthest byte first, MSB first
    if (regs.size() != n) regs.assign(n, 0);
    for (size_t i = n; i-- > 0;)
      for (int bit = 7; bit >= 0; --bit) clock_in((b[i] >> bit) & 1);
    shifts++;
  }
  void clock_in(int v) {
    // Q7 of register k feeds SER of register k+1
    for (size_t k = regs.size(); k-- > 0;) {
      const int carry = k ? (regs[k - 1] >> 7) & 1 : v;
      regs[k] = uint8_t((regs[k] << 1) | carry);
    }
  }
  void latch() override { out = regs; latches++; check(); }
  void set_polarity(bool s) override { pol = s; check(); }
  void set_pulse(bool on) override { pulse = on; check(); if (on) pulses++; }
  void check() {
    auto r = flipflaps::evaluate_pulse(layout, out, pol, pulse);
    for (auto& e : r.errors) errors.push_back(e);
    if (pulse) {
      last = r;
      for (auto& c : r.coils) energized.push_back(c);
      max_coils = std::max(max_coils, r.coils.size());
    }
  }
  const flipflaps::Layout& layout;
  std::vector<uint8_t> regs, out;
  bool pol = true, pulse = false;
  int shifts = 0, latches = 0, pulses = 0;
  size_t max_coils = 0;
  flipflaps::PulseResult last;
  std::vector<flipflaps::CoilCurrent> energized;
  std::vector<std::string> errors;
};
