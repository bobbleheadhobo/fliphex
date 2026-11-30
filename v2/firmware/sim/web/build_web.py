"""Build the browser simulator: the firmware core compiled to WebAssembly, plus a
self-contained index.html, in this folder.

    pip install ziglang==0.14.0           # once: Zig compiles C++ to WebAssembly
    python3 firmware/sim/web/build_web.py
    python3 -m http.server -d firmware/sim/web 8000   # then open http://localhost:8000

page.html is the page itself; index.html wraps it in a full HTML document for any
static host (GitHub Pages, a local server). The published artifact uses page.html.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
CORE = os.path.join(SIM, "..", "esphome", "components", "flipflaps")


def zig():
    try:
        import ziglang  # noqa: F401
        return [sys.executable, "-m", "ziglang"]
    except ImportError:
        return [os.environ.get("ZIG", "zig")]


def main():
    srcs = [os.path.join(SIM, "wasm_sim.cpp")] + sorted(
        os.path.join(CORE, f) for f in os.listdir(CORE) if f.startswith("ffl_") and f.endswith(".cpp"))
    out = os.path.join(HERE, "flipflaps_sim.wasm")
    subprocess.run(zig() + ["c++", "-target", "wasm32-wasi", "-mexec-model=reactor", "-O2", "-std=c++17",
                            "-fno-exceptions", "-s", "-I", CORE, "-I", SIM, *srcs, "-o", out], check=True)
    page = open(os.path.join(HERE, "page.html")).read()
    with open(os.path.join(HERE, "index.html"), "w") as f:
        f.write("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">\n"
                "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,viewport-fit=cover\">\n"
                "<style>body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>\n</head><body>\n"
                + page + "\n</body></html>\n")
    print(f"wrote {out} ({os.path.getsize(out) // 1024} KB) and index.html")


if __name__ == "__main__":
    main()
