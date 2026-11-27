#!/usr/bin/env python3
"""Verify that the PCB generator (electronics/gen/circuit.py) wires the
74HC595 outputs exactly as the firmware encoder expects. Run after building
the host tests: python3 tools/check_bitmap.py build/dump_bitmap"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "electronics", "gen"))
import circuit  # noqa: E402

fw = json.loads(subprocess.check_output([sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "build", "dump_bitmap")]))
bad = 0
for t in fw:
    b = circuit.shift_bits(t["rows"], t["cols"])
    for k in ("col_h", "row_set", "col_l", "row_rst"):
        if b[k] != t[k]:
            print("MISMATCH", t["rows"], t["cols"], k); bad += 1
    if 2 * b["per_group"] != t["frame_bytes"]:
        print("MISMATCH frame bytes", t["rows"], t["cols"]); bad += 1
    if sorted(t["active_low"]) != sorted(b["col_h"] + b["row_rst"]):
        print("MISMATCH active-low", t["rows"], t["cols"]); bad += 1
print("bit maps match" if not bad else f"{bad} mismatches")
sys.exit(1 if bad else 0)
