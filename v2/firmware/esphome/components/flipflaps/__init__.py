"""ESPHome external component: FlipFlaps flip-dot wall.

    external_components:
      - source: { type: local, path: components }
    display:
      - platform: flipflaps
        ...
The flip engine (diffing, effects, batching, calibration) is the portable
C++ in the ffl_* files here (no ESP-IDF); the host build (firmware/CMakeLists.txt)
compiles the same files for the tests and the simulator.
"""
CODEOWNERS = []
