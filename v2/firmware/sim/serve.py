#!/usr/bin/env python3
"""Browser simulator for the FlipFlaps firmware core.

    cmake -S .. -B ../build-rel -DCMAKE_BUILD_TYPE=Release && make -C ../build-rel flipsim
    python3 serve.py --grid 5x3      # then open http://localhost:8080

Runs the real C++ engine (flipsim) and streams its pulses to viewer.html
over Server-Sent Events. Buttons in the page send commands back.
"""
import argparse, http.server, json, os, queue, subprocess, threading

HERE = os.path.dirname(os.path.abspath(__file__))
clients, layout_msg = [], {"v": None}


def pump(proc):
    for line in proc.stdout:
        line = line.strip()
        if not line:
            continue
        if '"type":"layout"' in line:
            layout_msg["v"] = line
        for q in list(clients):
            q.put(line)


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = open(os.path.join(HERE, "viewer.html"), "rb").read()
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)
        elif self.path == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream"); self.send_header("Cache-Control", "no-cache"); self.end_headers()
            q = queue.Queue()
            clients.append(q)
            try:
                if layout_msg["v"]:
                    self.wfile.write(f"data: {layout_msg['v']}\n\n".encode())
                while True:
                    self.wfile.write(f"data: {q.get()}\n\n".encode()); self.wfile.flush()
            except Exception:
                pass
            finally:
                clients.remove(q)
        else:
            self.send_response(404); self.end_headers()

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        cmd = self.rfile.read(n).decode().strip().replace("\n", " ")
        self.server.proc.stdin.write(cmd + "\n"); self.server.proc.stdin.flush()
        self.send_response(204); self.end_headers()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", default="2x1")
    ap.add_argument("--scene", default="life")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--bin", default=os.path.join(HERE, "..", "build-rel", "flipsim"))
    a = ap.parse_args()
    proc = subprocess.Popen([a.bin, "--grid", a.grid, "--scene", a.scene], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    threading.Thread(target=pump, args=(proc,), daemon=True).start()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), H)
    srv.proc = proc
    print(f"FlipFlaps simulator on http://127.0.0.1:{a.port}  (grid {a.grid})")
    srv.serve_forever()
