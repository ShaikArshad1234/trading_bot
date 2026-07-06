"""
A tiny local mock of the Binance Futures REST API, used ONLY to demonstrate
and smoke-test the CLI's full request/response/logging cycle without
needing outbound internet access. This is not part of the deliverable
bot itself -- it exists purely so the client/CLI code can be exercised
end-to-end in this environment.

Run: python tests/mock_binance_server.py
"""

import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

_next_order_id = [1000]


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/fapi/v1/order":
            qs = parse_qs(parsed.query)
            symbol = qs.get("symbol", ["UNKNOWN"])[0]
            side = qs.get("side", ["BUY"])[0]
            order_type = qs.get("type", ["MARKET"])[0]
            quantity = qs.get("quantity", ["0"])[0]
            price = qs.get("price", [None])[0]

            _next_order_id[0] += 1
            resp = {
                "orderId": _next_order_id[0],
                "symbol": symbol,
                "status": "FILLED" if order_type == "MARKET" else "NEW",
                "clientOrderId": f"mock-{_next_order_id[0]}",
                "price": price or "0",
                "avgPrice": "65123.40" if order_type == "MARKET" else "0",
                "origQty": quantity,
                "executedQty": quantity if order_type == "MARKET" else "0",
                "side": side,
                "type": order_type,
                "updateTime": int(time.time() * 1000),
            }
            self._send_json(200, resp)
        else:
            self._send_json(404, {"code": -1, "msg": "Not found"})

    def do_GET(self):
        if self.path.startswith("/fapi/v1/ping"):
            self._send_json(200, {})
        else:
            self._send_json(404, {"code": -1, "msg": "Not found"})

    def log_message(self, fmt, *args):
        pass  # keep test output quiet


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8899), Handler)
    print("Mock Binance server running on http://127.0.0.1:8899")
    server.serve_forever()
