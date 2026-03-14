"""
bot/client.py
-------------
Low-level Binance Futures Testnet API wrapper.

Responsibilities:
- Authenticate requests via HMAC-SHA256 signature
- Sync local clock to Binance server time (fixes -1021 timestamp errors)
- Send signed REST calls to the Testnet endpoint
- Return raw API JSON responses
- Raise domain-specific exceptions on API / network errors

The client intentionally contains NO business logic -- that lives in orders.py.
"""

import hashlib
import hmac
import logging
import time
import urllib.parse
from typing import Any

import requests

from config import BINANCE_API_KEY, BINANCE_API_SECRET, TESTNET_BASE_URL

logger = logging.getLogger(__name__)

# Connection and read timeouts (seconds)
_CONNECT_TIMEOUT = 5
_READ_TIMEOUT = 10


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx response or error payload."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error [{code}]: {message}")


class BinanceNetworkError(Exception):
    """Raised on network-level failures (connection refused, timeout, etc.)."""


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.

    On init, fetches Binance server time and stores a clock offset so that
    every signed request uses a timestamp that matches the server's clock.
    This prevents error -1021 (timestamp out of sync).

    Usage:
        client = BinanceClient()
        response = client.create_order(symbol="BTCUSDT", side="BUY",
                                       type="MARKET", quantity=0.01)
    """

    def __init__(self) -> None:
        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": BINANCE_API_KEY})
        self._time_offset_ms: int = 0
        self._sync_server_time()
        logger.info("BinanceClient initialised -- base URL: %s", TESTNET_BASE_URL)

    # ------------------------------------------------------------------
    # Clock sync
    # ------------------------------------------------------------------

    def _sync_server_time(self) -> None:
        """
        Fetch Binance server time and compute a local clock offset.

        Binance rejects timestamps that differ from server time by more than
        1000 ms (error -1021). Local clocks can drift, especially inside
        VMs or containers. We store the offset and apply it to every
        subsequent timestamp so requests always land within the valid window.

        This method is called once on __init__ and is non-fatal: if the
        request fails, offset stays 0 and the local clock is used instead.
        """
        url = f"{TESTNET_BASE_URL}/fapi/v1/time"
        try:
            local_before = int(time.time() * 1000)
            resp = self._session.get(url, timeout=(_CONNECT_TIMEOUT, _READ_TIMEOUT))
            local_after = int(time.time() * 1000)
            server_time = resp.json()["serverTime"]
            # Midpoint of the round-trip approximates true local send time
            local_mid = (local_before + local_after) // 2
            self._time_offset_ms = server_time - local_mid
            logger.info(
                "Clock sync -- server=%d local_mid=%d offset=%+d ms",
                server_time, local_mid, self._time_offset_ms,
            )
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("Clock sync failed, falling back to local time: %s", exc)

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def create_order(self, **params: Any) -> dict:
        """
        Place an order on Binance Futures Testnet.

        Keyword Args:
            symbol (str):        Trading pair, e.g. "BTCUSDT".
            side (str):          "BUY" or "SELL".
            type (str):          "MARKET", "LIMIT", etc.
            quantity (float):    Order size.
            price (float):       Required for LIMIT orders.
            stopPrice (float):   Required for STOP_LIMIT orders.
            timeInForce (str):   Required for LIMIT orders (e.g. "GTC").

        Returns:
            Parsed JSON response dict from Binance.

        Raises:
            BinanceAPIError:     On API-level errors.
            BinanceNetworkError: On connectivity failures.
        """
        logger.info(
            "Sending POST /fapi/v1/order | payload=%s",
            {k: v for k, v in params.items()},
        )
        response = self._signed_post("/fapi/v1/order", params)
        logger.info("API response: %s", response)
        return response

    def get_account_info(self) -> dict:
        """
        Fetch account balance and position information.

        Returns:
            Parsed JSON response dict.
        """
        logger.info("Fetching account info")
        response = self._signed_get("/fapi/v2/account", {})
        logger.debug("Account info received")
        return response

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _signed_post(self, path: str, params: dict) -> dict:
        params = self._attach_timestamp(params)
        params["signature"] = self._sign(params)
        url = f"{TESTNET_BASE_URL}{path}"

        try:
            resp = self._session.post(
                url,
                params=params,
                timeout=(_CONNECT_TIMEOUT, _READ_TIMEOUT),
            )
        except requests.exceptions.Timeout as exc:
            msg = f"Request timed out: {exc}"
            logger.error(msg)
            raise BinanceNetworkError(msg) from exc
        except requests.exceptions.ConnectionError as exc:
            msg = f"Connection error: {exc}"
            logger.error(msg)
            raise BinanceNetworkError(msg) from exc

        return self._handle_response(resp)

    def _signed_get(self, path: str, params: dict) -> dict:
        params = self._attach_timestamp(params)
        params["signature"] = self._sign(params)
        url = f"{TESTNET_BASE_URL}{path}"

        try:
            resp = self._session.get(
                url,
                params=params,
                timeout=(_CONNECT_TIMEOUT, _READ_TIMEOUT),
            )
        except requests.exceptions.Timeout as exc:
            msg = f"Request timed out: {exc}"
            logger.error(msg)
            raise BinanceNetworkError(msg) from exc
        except requests.exceptions.ConnectionError as exc:
            msg = f"Connection error: {exc}"
            logger.error(msg)
            raise BinanceNetworkError(msg) from exc

        return self._handle_response(resp)

    def _attach_timestamp(self, params: dict) -> dict:
        """
        Attach a Binance-compatible timestamp to the params dict.

        Applies the stored clock offset so the timestamp matches Binance
        server time even when the local system clock has drifted.
        """
        params = dict(params)  # shallow copy -- don't mutate caller's dict
        params["timestamp"] = int(time.time() * 1000) + self._time_offset_ms
        return params

    @staticmethod
    def _sign(params: dict) -> str:
        """
        Generate an HMAC-SHA256 signature over the URL-encoded query string.
        Required by all Binance SIGNED endpoints.
        """
        query_string = urllib.parse.urlencode(params)
        return hmac.new(
            BINANCE_API_SECRET.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def _handle_response(resp: requests.Response) -> dict:
        """
        Parse the HTTP response and raise on errors.

        Raises:
            BinanceAPIError: On non-2xx status or JSON error payload.
        """
        try:
            data = resp.json()
        except ValueError as exc:
            raise BinanceAPIError(-1, f"Non-JSON response: {resp.text}") from exc

        if not resp.ok:
            code = data.get("code", resp.status_code)
            message = data.get("msg", resp.text)
            logger.error("Binance API error [%s]: %s", code, message)
            raise BinanceAPIError(code, message)

        return data