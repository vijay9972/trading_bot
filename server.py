"""
server.py
---------
Lightweight Flask backend that bridges the UI (ui/index.html) to the
trading bot's Python order logic (bot/orders.py).

Run:
    python server.py

Then open ui/index.html in your browser (or visit http://localhost:5000).

Endpoints:
    POST /place-order   — place a market, limit, or stop-limit order
    GET  /health        — liveness check
"""

import logging

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from bot.logging_config import setup_logging
from bot.validators import validate_all
from bot.orders import place_market_order, place_limit_order, place_stop_limit_order
from bot.client import BinanceAPIError, BinanceNetworkError

# ── Bootstrap ────────────────────────────────────────────────────────────────

setup_logging()
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder="ui", static_url_path="")
CORS(app)  # allow browser requests from file:// or any local origin


# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the trading terminal UI directly from Flask."""
    return send_from_directory("ui", "index.html")


@app.route("/health", methods=["GET"])
def health():
    """Simple liveness check."""
    return jsonify({"status": "ok"})


@app.route("/place-order", methods=["POST"])
def place_order():
    """
    Place an order on Binance Futures Testnet.

    Request body (JSON):
        symbol      str   e.g. "BTCUSDT"
        side        str   "BUY" | "SELL"
        order_type  str   "MARKET" | "LIMIT" | "STOP_LIMIT"
        quantity    float e.g. 0.01
        price       float required for LIMIT / STOP_LIMIT
        stop_price  float required for STOP_LIMIT

    Response (JSON):
        On success: { order_id, client_order_id, symbol, side, type,
                      status, orig_qty, executed_qty, avg_price }
        On error:   { error: "<message>" }  with appropriate HTTP status
    """
    body = request.get_json(silent=True) or {}

    symbol     = body.get("symbol", "")
    side       = body.get("side", "")
    order_type = body.get("order_type", "")
    quantity   = body.get("quantity")
    price      = body.get("price")
    stop_price = body.get("stop_price")

    logger.info(
        "Incoming order request — symbol=%s side=%s type=%s qty=%s",
        symbol, side, order_type, quantity,
    )

    # ── Validate ──────────────────────────────────────────────────────────────
    try:
        validated = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=float(quantity) if quantity is not None else 0,
            price=float(price) if price is not None else None,
            stop_price=float(stop_price) if stop_price is not None else None,
        )
    except (ValueError, TypeError) as exc:
        logger.warning("Validation error: %s", exc)
        return jsonify({"error": str(exc)}), 400

    # ── Dispatch ──────────────────────────────────────────────────────────────
    try:
        ot = validated["order_type"]

        if ot == "MARKET":
            result = place_market_order(
                symbol=validated["symbol"],
                side=validated["side"],
                quantity=validated["quantity"],
            )
        elif ot == "LIMIT":
            result = place_limit_order(
                symbol=validated["symbol"],
                side=validated["side"],
                quantity=validated["quantity"],
                price=validated["price"],
            )
        elif ot == "STOP_LIMIT":
            result = place_stop_limit_order(
                symbol=validated["symbol"],
                side=validated["side"],
                quantity=validated["quantity"],
                price=validated["price"],
                stop_price=validated["stop_price"],
            )
        else:
            return jsonify({"error": f"Unhandled order type: {ot}"}), 400

    except BinanceAPIError as exc:
        logger.error("BinanceAPIError [%s]: %s", exc.code, exc.message)
        return jsonify({"error": f"Binance API error [{exc.code}]: {exc.message}"}), 502

    except BinanceNetworkError as exc:
        logger.error("BinanceNetworkError: %s", exc)
        return jsonify({"error": f"Network error: {exc}"}), 503

    except Exception as exc:  # pylint: disable=broad-except
        logger.exception("Unexpected error")
        return jsonify({"error": f"Unexpected error: {exc}"}), 500

    logger.info("Order placed successfully — orderId=%s", result.get("order_id"))
    return jsonify(result), 200


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print()
    print("  ⬡  BinanceBot server starting...")
    print("  →  API  : http://localhost:5000/place-order")
    print("  →  UI   : http://localhost:5000")
    print("  →  Logs : logs/trading_bot.log")
    print()
    app.run(host="0.0.0.0", port=5000, debug=False)
