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
    # the generated netlist itself: each gate net on the expected 595 output,
    # and each register's /OE on the group of the lines it drives
    parts, _, info = circuit.build(t["rows"], t["cols"])
    qpin = {15: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7}
    want = {}
    for c in range(t["cols"]):
        want[f"G_CH{c}"], want[f"G_CL{c}"] = (t["col_h"][c], "OE_SET_N"), (t["col_l"][c], "OE_RST_N")
    for r in range(t["rows"]):
        want[f"G_RS{r}"], want[f"G_RR{r}"] = (t["row_set"][r], "OE_SET_N"), (t["row_rst"][r], "OE_RST_N")
    seen = set()
    for p in parts:
        if p.kind != "595":
            continue
        k = int(p.ref[1:]) - 1
        for pin, q in qpin.items():
            net = p.pins[pin]
            if net in want:
                bit, oe = want[net]
                seen.add(net)
                if bit != 8 * k + q:
                    print("MISMATCH netlist", t["rows"], t["cols"], net, "on", p.ref, "Q", q); bad += 1
                if p.pins[13] != oe:
                    print("MISMATCH /OE", t["rows"], t["cols"], p.ref, p.pins[13], "drives", net); bad += 1
    if seen != set(want):
        print("MISMATCH unconnected gate nets", sorted(set(want) - seen)); bad += 1
print("bit maps and netlist match" if not bad else f"{bad} mismatches")
sys.exit(1 if bad else 0)
