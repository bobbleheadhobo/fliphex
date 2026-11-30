// flipflaps/hal.h - the only hardware the engine touches.
#pragma once
#include <cstddef>
#include <cstdint>

namespace flipflaps {

// Shift-chain bus shared by all modules:
//   DATA/CLK -> 74HC595 chain, LATCH -> all RCLK pins,
//   POL      -> selects SET or RESET driver group,
//   PULSE    -> enables the selected group (through each module's hardware
//               on-time limiter).
class DriveBus {
 public:
  virtual ~DriveBus() = default;
  // Shift `n` bytes. bytes[0] is for the register NEAREST the controller,
  // so implementations must clock out bytes[n-1] first, each MSB first.
  virtual void shift(const uint8_t* bytes, size_t n) = 0;
  virtual void latch() = 0;
  virtual void set_polarity(bool set_group) = 0;
  virtual void set_pulse(bool on) = 0;
};

}  // namespace flipflaps
