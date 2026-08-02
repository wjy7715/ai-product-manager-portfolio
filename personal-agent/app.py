"""多智能体任务助手 Web Demo：python app.py 后访问 http://127.0.0.1:8020。"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from agent import TaskAssistant

ROOT = Path(__file__).resolve().parent
ASSISTANT = TaskAssistant()


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, content_type: str, status: int = 200):
        self.send_response(status); self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            return self._send((ROOT / "web" / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/state":
            return self._send(json.dumps(ASSISTANT.store.read(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        self._send(b"Not found", "text/plain", 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/run":
            return self._send(b"Not found", "text/plain", 404)
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))
            request = str(data.get("request", "")).strip()
            if not request:
                raise ValueError("请输入任务")
            result = ASSISTANT.run(request, bool(data.get("approved", False)))
            self._send(json.dumps(result, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        except (ValueError, json.JSONDecodeError) as exc:
            self._send(json.dumps({"error": str(exc)}, ensure_ascii=False).encode(), "application/json; charset=utf-8", 400)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8020), Handler)
    print("多智能体助手 Demo: http://127.0.0.1:8020")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
