// The simulators' virtual panel: a 74HC595 chain whose latched bits are decoded by
// the electrical model on every change, so every pulse the engine sends is checked.
// Shared by flipsim.cpp (desktop) and wasm_sim.cpp (browser).
#pragma once
#include <cstdio>
#include <vector>

#include "ffl_electrical.h"
#include "ffl_hal.h"
#include "ffl_layout.h"

namespace flipflaps {

struct VirtualPanel : DriveBus {
  explicit VirtualPanel(const Layout& l) : layout(l) { regs.assign(l.chain_bytes(), 0); latched = regs; }
  void shift(const uint8_t* b, size_t n) override {
    if (regs.size() != n) regs.assign(n, 0);
    for (size_t i = n; i-- > 0;)
      for (int bit = 7; bit >= 0; --bit) {
        const int v = (b[i] >> bit) & 1;
        for (size_t k = regs.size(); k-- > 0;) {
          const int carry = k ? (regs[k - 1] >> 7) & 1 : v;
          regs[k] = uint8_t((regs[k] << 1) | carry);
        }
      }
  }
  void latch() override { latched = regs; changed(); }
  void set_polarity(bool s) override { pol = s; changed(); }
  void set_pulse(bool on) override { pulse = on; changed(); }
  void changed() {
    auto r = evaluate_pulse(layout, latched, pol, pulse);
    errors += r.errors.size();
    for (auto& e : r.errors) std::fprintf(stderr, "ELECTRICAL ERROR: %s\n", e.c_str());
    current = r;
  }
  const Layout& layout;
  std::vector<uint8_t> regs, latched;
  bool pol = true, pulse = false;
  size_t errors = 0;
  PulseResult current;
};

}  // namespace flipflaps
