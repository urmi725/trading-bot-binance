"""
Binance Futures Testnet REST client.

Wraps raw HMAC-signed requests so the rest of the codebase never touches
authentication details directly.  Uses only the standard library + requests
to keep the dependency footprint minimal.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger(__name__)

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10  # seconds
RECV_WINDOW = 5000    # milliseconds


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx status or an error payload."""

    def __init__(self, code: int, message: str, http_status: int = 0):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(f"Binance API error {code}: {message} (HTTP {http_status})")


class BinanceClient:
    """Thin, synchronous Binance Futures Testnet REST client."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must both be provided.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceClient initialised | base_url=%s", self._base_url)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """Append timestamp + signature to params dict (mutates and returns it)."""
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        query_string = urlencode(params)
        signature = hmac.new(self._api_secret, query_string.encode(), hashlib.sha256).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request and return parsed JSON.

        Args:
            method:   HTTP verb (GET, POST, DELETE).
            endpoint: API path, e.g. '/fapi/v1/order'.
            params:   Query / body parameters.
            signed:   Whether HMAC signature is needed.

        Returns:
            Parsed JSON response.

        Raises:
            BinanceAPIError: on API-level errors.
            requests.RequestException: on network-level errors.
        """
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{self._base_url}{endpoint}"
        logger.debug("→ %s %s | params=%s", method.upper(), url, {k: v for k, v in params.items() if k != "signature"})

        try:
            if method.upper() == "GET":
                response = self._session.get(url, params=params, timeout=DEFAULT_TIMEOUT)
            elif method.upper() == "POST":
                response = self._session.post(url, data=params, timeout=DEFAULT_TIMEOUT)
            elif method.upper() == "DELETE":
                response = self._session.delete(url, params=params, timeout=DEFAULT_TIMEOUT)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise
        except requests.Timeout:
            logger.error("Request timed out after %ss: %s %s", DEFAULT_TIMEOUT, method, url)
            raise

        logger.debug("← HTTP %s | %s", response.status_code, response.text[:500])

        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            raise

        # Binance signals errors either via HTTP 4xx/5xx with a JSON body
        # containing 'code' (negative int) and 'msg', or rarely via HTTP 200
        # with an error code embedded.
        if isinstance(data, dict) and data.get("code", 0) < 0:
            error_code = data["code"]
            error_msg = data.get("msg", "Unknown error")
            logger.error("Binance API error | code=%s | msg=%s", error_code, error_msg)
            raise BinanceAPIError(code=error_code, message=error_msg, http_status=response.status_code)

        if not response.ok:
            logger.error("HTTP error %s | body=%s", response.status_code, response.text[:200])
            response.raise_for_status()

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> dict:
        """Ping the server and return server time (useful for connectivity check)."""
        return self._request("GET", "/fapi/v1/time")

    def get_exchange_info(self, symbol: Optional[str] = None) -> dict:
        """Return exchange info, optionally filtered to a single symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    def get_account(self) -> dict:
        """Return account info including balances."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """
        Place a new futures order.

        Args:
            symbol:        e.g. 'BTCUSDT'
            side:          'BUY' or 'SELL'
            order_type:    'MARKET', 'LIMIT', or 'STOP_MARKET'
            quantity:      order quantity as string
            price:         limit price (required for LIMIT)
            stop_price:    stop trigger price (required for STOP_MARKET)
            time_in_force: 'GTC', 'IOC', 'FOK' (ignored for MARKET)

        Returns:
            Binance order response dict.
        """
        params: dict = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if not price:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if not stop_price:
                raise ValueError("stopPrice is required for STOP_MARKET orders.")
            params["stopPrice"] = stop_price

        logger.info(
            "Placing order | symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            symbol, side, order_type, quantity, price, stop_price,
        )

        response = self._request("POST", "/fapi/v1/order", params=params, signed=True)
        logger.info(
            "Order placed   | orderId=%s status=%s executedQty=%s avgPrice=%s",
            response.get("orderId"),
            response.get("status"),
            response.get("executedQty"),
            response.get("avgPrice"),
        )
        return response
