"""
Thin wrapper around the Binance USDT-M Futures REST API (Testnet).

Implemented with plain `requests` calls (HMAC-SHA256 signing) rather than
the `python-binance` package so the bot has a minimal, transparent
dependency footprint and full control over logging/error handling. The
same class could be re-pointed at `python-binance` internally without
changing its public interface.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot")

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW_MS = 5000
REQUEST_TIMEOUT_S = 10


class BinanceAPIError(Exception):
    """Raised when Binance returns an error response (4xx/5xx with a code)."""

    def __init__(self, status_code: int, code: Optional[int], message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code} (HTTP {status_code}): {message}")


class BinanceNetworkError(Exception):
    """Raised on connection/timeout failures talking to Binance."""


class FuturesTestnetClient:
    """Minimal signed REST client for Binance Futures Testnet (USDT-M)."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = DEFAULT_BASE_URL,
        session: Optional[requests.Session] = None,
    ):
        if not api_key or not api_secret:
            raise ValueError("Both api_key and api_secret are required.")
        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ------------------------------------------------------------------ #
    # Low-level request plumbing
    # ------------------------------------------------------------------ #
    def _sign(self, params: Dict[str, Any]) -> str:
        query = urlencode(params, doseq=True)
        signature = hmac.new(self.api_secret, query.encode("utf-8"), hashlib.sha256).hexdigest()
        return f"{query}&signature={signature}"

    def _request(
        self, method: str, path: str, params: Optional[Dict[str, Any]] = None, signed: bool = False
    ) -> Dict[str, Any]:
        params = dict(params or {})
        url = f"{self.base_url}{path}"

        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params["recvWindow"] = RECV_WINDOW_MS
            query = self._sign(params)
            full_url = f"{url}?{query}"
            log_params = {k: v for k, v in params.items()}
        else:
            full_url = url
            log_params = params

        logger.debug("REQUEST %s %s | params=%s", method, path, log_params)

        try:
            if signed:
                response = self.session.request(method, full_url, timeout=REQUEST_TIMEOUT_S)
            else:
                response = self.session.request(method, full_url, params=params, timeout=REQUEST_TIMEOUT_S)
        except requests.exceptions.Timeout as exc:
            logger.error("Network timeout calling %s %s: %s", method, path, exc)
            raise BinanceNetworkError(f"Request to {path} timed out.") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error calling %s %s: %s", method, path, exc)
            raise BinanceNetworkError(f"Could not connect to {self.base_url}.") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected network error calling %s %s: %s", method, path, exc)
            raise BinanceNetworkError(str(exc)) from exc

        logger.debug("RESPONSE %s %s | status=%s body=%s", method, path, response.status_code, response.text)

        try:
            body = response.json()
        except ValueError:
            body = {"raw": response.text}

        if not response.ok:
            code = body.get("code") if isinstance(body, dict) else None
            message = body.get("msg") if isinstance(body, dict) else str(body)
            logger.error(
                "API error on %s %s -> HTTP %s code=%s msg=%s",
                method, path, response.status_code, code, message,
            )
            raise BinanceAPIError(response.status_code, code, message or "Unknown error")

        return body

    # ------------------------------------------------------------------ #
    # Public endpoints
    # ------------------------------------------------------------------ #
    def ping(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/ping")

    def get_server_time(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/time")

    def get_exchange_info(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v1/exchangeInfo")

    # ------------------------------------------------------------------ #
    # Signed (account/trade) endpoints
    # ------------------------------------------------------------------ #
    def get_account(self) -> Dict[str, Any]:
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """Place an order on Binance Futures Testnet.

        Maps our internal order_type ("MARKET", "LIMIT", "STOP_LIMIT") onto
        the Binance Futures `type` values ("MARKET", "LIMIT", "STOP").
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
        }

        if order_type == "MARKET":
            params["type"] = "MARKET"
        elif order_type == "LIMIT":
            params["type"] = "LIMIT"
            params["price"] = price
            params["timeInForce"] = time_in_force
        elif order_type == "STOP_LIMIT":
            params["type"] = "STOP"
            params["price"] = price
            params["stopPrice"] = stop_price
            params["timeInForce"] = time_in_force
        else:
            raise ValueError(f"Unsupported order_type: {order_type}")

        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        return self._request(
            "GET", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}, signed=True
        )

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        return self._request(
            "DELETE", "/fapi/v1/order", params={"symbol": symbol, "orderId": order_id}, signed=True
        )
