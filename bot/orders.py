"""
bot/orders.py
-------------
Business logic / service layer for order placement.

Responsibilities:
- Build Binance-compatible order payloads
- Delegate API calls to BinanceClient
- Format and return structured response dicts
- Keep client.py free of domain logic

Functions exposed to callers (e.g. cli.py):
    place_market_order()
    place_limit_order()
    place_stop_limit_order()
"""

import logging
from typing import Any

from bot.client import BinanceClient, BinanceAPIError, BinanceNetworkError

logger = logging.getLogger(__name__)

# Shared client instance (one TCP connection pool per process)
_client = BinanceClient()


# ---------------------------------------------------------------------------
# Public order functions
# ---------------------------------------------------------------------------

def place_market_order(symbol: str, side: str, quantity: float) -> dict:
    """
    Execute a MARKET order on Binance Futures Testnet.

    Args:
        symbol:   Trading pair (e.g. "BTCUSDT").
        side:     "BUY" or "SELL".
        quantity: Number of contracts / coins.

    Returns:
        Formatted response dict — see _format_response().

    Raises:
        BinanceAPIError:     On API rejection.
        BinanceNetworkError: On connectivity failure.
    """
    logger.info(
        "Order Request: %s %s MARKET qty=%s", symbol, side, quantity
    )

    payload = {
        "symbol": symbol,
        "side": side,
        "type": "MARKET",
        "quantity": quantity,
    }

    raw = _client.create_order(**payload)
    result = _format_response(raw)

    logger.info(
        "API Response: orderId=%s status=%s executedQty=%s avgPrice=%s",
        result["order_id"],
        result["status"],
        result["executed_qty"],
        result["avg_price"],
    )
    return result


def place_limit_order(
    symbol: str, side: str, quantity: float, price: float
) -> dict:
    """
    Execute a LIMIT order (GTC) on Binance Futures Testnet.

    Args:
        symbol:   Trading pair.
        side:     "BUY" or "SELL".
        quantity: Order size.
        price:    Limit price.

    Returns:
        Formatted response dict.
    """
    logger.info(
        "Order Request: %s %s LIMIT qty=%s price=%s",
        symbol, side, quantity, price,
    )

    payload = {
        "symbol": symbol,
        "side": side,
        "type": "LIMIT",
        "quantity": quantity,
        "price": price,
        "timeInForce": "GTC",  # Good Till Cancel — standard default
    }

    raw = _client.create_order(**payload)
    result = _format_response(raw)

    logger.info(
        "API Response: orderId=%s status=%s executedQty=%s avgPrice=%s",
        result["order_id"],
        result["status"],
        result["executed_qty"],
        result["avg_price"],
    )
    return result


def place_stop_limit_order(
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    stop_price: float,
) -> dict:
    """
    Execute a STOP_LIMIT order on Binance Futures Testnet.

    The order triggers when the market reaches stop_price, then places a
    LIMIT order at price.

    Args:
        symbol:     Trading pair.
        side:       "BUY" or "SELL".
        quantity:   Order size.
        price:      Limit price (execution price after trigger).
        stop_price: Trigger price.

    Returns:
        Formatted response dict.
    """
    logger.info(
        "Order Request: %s %s STOP_LIMIT qty=%s price=%s stopPrice=%s",
        symbol, side, quantity, price, stop_price,
    )

    payload = {
        "symbol": symbol,
        "side": side,
        "type": "STOP",       # Binance Futures uses "STOP" for stop-limit
        "quantity": quantity,
        "price": price,
        "stopPrice": stop_price,
        "timeInForce": "GTC",
    }

    raw = _client.create_order(**payload)
    result = _format_response(raw)

    logger.info(
        "API Response: orderId=%s status=%s executedQty=%s",
        result["order_id"],
        result["status"],
        result["executed_qty"],
    )
    return result


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _format_response(raw: dict) -> dict[str, Any]:
    """
    Normalise Binance API response to a consistent internal dict.

    Binance may return avgPrice as "0" for pending LIMIT orders — we keep
    it as-is and let the display layer decide how to present it.

    Args:
        raw: Raw JSON dict from Binance API.

    Returns:
        Normalised dict with keys:
            order_id, client_order_id, symbol, side, type,
            status, orig_qty, executed_qty, avg_price
    """
    return {
        "order_id": raw.get("orderId", "N/A"),
        "client_order_id": raw.get("clientOrderId", "N/A"),
        "symbol": raw.get("symbol", "N/A"),
        "side": raw.get("side", "N/A"),
        "type": raw.get("type", "N/A"),
        "status": raw.get("status", "N/A"),
        "orig_qty": raw.get("origQty", "N/A"),
        "executed_qty": raw.get("executedQty", "0"),
        "avg_price": raw.get("avgPrice") or raw.get("price", "N/A"),
    }
