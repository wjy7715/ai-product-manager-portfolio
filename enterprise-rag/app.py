"""企业知识库 Web Demo：python app.py 后访问 http://127.0.0.1:8010。"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from rag import KnowledgeBase

ROOT = Path(__file__).resolve().parent
KB = KnowledgeBase()


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, content_type: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            return self._send((ROOT / "web" / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/docs":
            docs = [{k: s[k] for k in ("doc_id", "title", "section", "source")} for s in KB.sections]
            return self._send(json.dumps(docs, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        self._send(b"Not found", "text/plain", 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/ask":
            return self._send(b"Not found", "text/plain", 404)
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))
            question = str(data.get("question", "")).strip()
            if not question:
                raise ValueError("请输入问题")
            body = json.dumps(KB.answer(question), ensure_ascii=False).encode()
            self._send(body, "application/json; charset=utf-8")
        except (ValueError, json.JSONDecodeError) as exc:
            self._send(json.dumps({"error": str(exc)}, ensure_ascii=False).encode(), "application/json; charset=utf-8", 400)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8010), Handler)
    print("企业知识库 Demo: http://127.0.0.1:8010")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
