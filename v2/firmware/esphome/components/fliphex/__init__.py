"""ESPHome external component: Fliphex flip-dot wall.

    external_components:
      - source: { type: local, path: components }
    display:
      - platform: fliphex
        ...
The flip engine (diffing, effects, batching, calibration) is the portable
C++ core in firmware/core, copied in as the fhx_* files by tools/sync_core.py.
"""
CODEOWNERS = []
