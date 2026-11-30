// flipflaps/electrical.h - a model of the module's coil matrix used by tests
// and the simulator to check that every pulse energizes exactly the coils
// it should, in the right direction, with no sneak paths or shoot-through.
#pragma once
#include <cstdint>
#include <string>
#include <vector>

#include "ffl_layout.h"

namespace flipflaps {

struct CoilCurrent {
  PixelAddr addr;
  bool set_direction;  // true: COL -> node (pixel turns ON)
  bool direct;         // reached through exactly one coil (intended path)
};

struct PulseResult {
  std::vector<CoilCurrent> coils;
  std::vector<std::string> errors;  // shoot-through, sneak paths
};

// Line state of one module for the latched frame and the POL/PULSE pins.
PulseResult evaluate_pulse(const Layout& layout, const std::vector<uint8_t>& frame,
                           bool polarity_set, bool pulse_on);

}  // namespace flipflaps
