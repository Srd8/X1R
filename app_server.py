"""HTTP Server for Getgems NFT Gifts & GRAM Studio."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from gifts_service import build_custom_nft_gift, fetch_all_gifts, roll_lucky_gram


class StudioRequestHandler(SimpleHTTPRequestHandler):
    def _send_json(self, code: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path.startswith("/api/gifts"):
            self._send_json(200, {"ok": True, "gifts": fetch_all_gifts()})
            return
        super().do_GET()

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        payload = json.loads(raw or "{}")

        if self.path.startswith("/api/create-nft"):
            gift = build_custom_nft_gift(
                title=payload.get("title", ""),
                quality=payload.get("quality", "Standard"),
                image_url=payload.get("image"),
            )
            self._send_json(200, {"ok": True, "gift": gift.to_dict()})
            return

        if self.path.startswith("/api/roll"):
            result = roll_lucky_gram(
                balance=float(payload.get("balance", 100.0)),
                bet=float(payload.get("bet", 10.0)),
            )
            self._send_json(200, result)
            return

        self._send_json(404, {"ok": False, "error": "Not Found"})


def run_server(port: int = 8000) -> None:
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    server = ThreadingHTTPServer(("0.0.0.0", port), StudioRequestHandler)
    print(f"Running on http://localhost:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
