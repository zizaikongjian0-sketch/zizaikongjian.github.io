
#!/usr/bin/env python3
"""自在空间官网 + 长眠之地 API 一体化服务器"""
import http.server
import json
import os
import sys
import urllib.parse
import threading

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(ROOT, "user-system", "graveyard_data.json")
LOCK = threading.Lock()

def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def do_GET(self):
        if self.path == "/api/graveyard":
            with LOCK:
                data = load_data()
            self._send_json(data)
            return
        super().do_GET()

    def do_POST(self):
        if self.path == "/api/graveyard":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                entry = json.loads(body)
            except json.JSONDecodeError:
                self._send_json({"error": "invalid json"}, 400)
                return
            if not entry.get("name"):
                self._send_json({"error": "name required"}, 400)
                return
            entry.setdefault("reason", "")
            entry.setdefault("date", "")
            entry.setdefault("id", int(self.date_time_string().replace(" ", "")))
            with LOCK:
                data = load_data()
                data.insert(0, entry)
                save_data(data)
            self._send_json({"ok": True, "total": len(data)})
            return

        if self.path.startswith("/api/graveyard/"):
            try:
                idx = int(self.path.split("/")[-1])
            except ValueError:
                self._send_json({"error": "invalid index"}, 400)
                return
            with LOCK:
                data = load_data()
                if 0 <= idx < len(data):
                    removed = data.pop(idx)
                    save_data(data)
                    self._send_json({"ok": True, "removed": removed["name"], "total": len(data)})
                else:
                    self._send_json({"error": "index out of range"}, 404)
            return

        self._send_json({"error": "not found"}, 404)

    def _send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format, *args):
        if "/api/" in str(args[0]):
            sys.stdout.write("[API] %s\n" % (args[0] % args[1:]))

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"服务已启动: http://0.0.0.0:{port}")
    http.server.HTTPServer(("0.0.0.0", port), Handler).serve_forever()
