"""
cli.py
------
Command-line entry point for the Binance Futures Testnet Trading Bot.

Responsibilities:
- Parse and validate CLI arguments
- Route to the correct order service function
- Print formatted order request / response to stdout
- Exit with appropriate codes (0 = success, 1 = error)

Usage examples:

    # Market order
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    # Limit order
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT \
                  --quantity 0.01 --price 50000

    # Stop-limit order (bonus)
    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \
                  --quantity 0.01 --price 50000 --stop_price 49500
"""

import argparse
import sys
import logging

from bot.logging_config import setup_logging
from bot.validators import validate_all
from bot.orders import place_market_order, place_limit_order, place_stop_limit_order
from bot.client import BinanceAPIError, BinanceNetworkError

# Initialise logging before anything else
setup_logging()
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def _print_separator(char: str = "-", width: int = 40) -> None:
    print(char * width)


def _print_order_request(params: dict) -> None:
    """Pretty-print the validated order parameters before submission."""
    print()
    print("Order Request")
    _print_separator()
    print(f"  Symbol   : {params['symbol']}")
    print(f"  Side     : {params['side']}")
    print(f"  Type     : {params['order_type']}")
    print(f"  Quantity : {params['quantity']}")
    if params.get("price"):
        print(f"  Price    : {params['price']}")
    if params.get("stop_price"):
        print(f"  StopPrice: {params['stop_price']}")
    _print_separator()


def _print_order_response(result: dict) -> None:
    """Pretty-print the API response after a successful order."""
    print()
    print("Order Response")
    _print_separator()
    print(f"  Order ID     : {result['order_id']}")
    print(f"  Client OID   : {result['client_order_id']}")
    print(f"  Symbol       : {result['symbol']}")
    print(f"  Side         : {result['side']}")
    print(f"  Type         : {result['type']}")
    print(f"  Status       : {result['status']}")
    print(f"  Orig Qty     : {result['orig_qty']}")
    print(f"  Executed Qty : {result['executed_qty']}")
    print(f"  Avg Price    : {result['avg_price']}")
    _print_separator()
    print()
    print("✅  Order placed successfully")
    print()


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Binance Futures Testnet Trading Bot — CLI order placer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3000
  python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \\
                --quantity 0.01 --price 50000 --stop_price 49500
        """,
    )

    parser.add_argument(
        "--symbol",
        required=True,
        help="Trading pair (e.g. BTCUSDT, ETHUSDT)",
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order direction: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
        help="Order type: MARKET, LIMIT, or STOP_LIMIT",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        type=float,
        help="Order quantity (e.g. 0.01)",
    )
    parser.add_argument(
        "--price",
        type=float,
        default=None,
        help="Limit price — required for LIMIT and STOP_LIMIT orders",
    )
    parser.add_argument(
        "--stop_price",
        type=float,
        default=None,
        help="Stop trigger price — required for STOP_LIMIT orders",
    )

    return parser


# ---------------------------------------------------------------------------
# Order routing
# ---------------------------------------------------------------------------

def _dispatch(params: dict) -> dict:
    """
    Route to the correct order function based on validated order type.

    Args:
        params: Validated parameters dict from validate_all().

    Returns:
        Formatted order result dict.
    """
    order_type = params["order_type"]

    if order_type == "MARKET":
        return place_market_order(
            symbol=params["symbol"],
            side=params["side"],
            quantity=params["quantity"],
        )

    if order_type == "LIMIT":
        return place_limit_order(
            symbol=params["symbol"],
            side=params["side"],
            quantity=params["quantity"],
            price=params["price"],
        )

    if order_type == "STOP_LIMIT":
        return place_stop_limit_order(
            symbol=params["symbol"],
            side=params["side"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
        )

    # Should never reach here — validate_all() guards order type
    raise ValueError(f"Unhandled order type: {order_type}")


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    # ------------------------------------------------------------------ #
    # 1. Validate inputs
    # ------------------------------------------------------------------ #
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print(f"\n❌  ERROR: {exc}\n", file=sys.stderr)
        logger.error("Validation failed: %s", exc)
        sys.exit(1)

    # ------------------------------------------------------------------ #
    # 2. Display request summary
    # ------------------------------------------------------------------ #
    _print_order_request(validated)

    # ------------------------------------------------------------------ #
    # 3. Place order
    # ------------------------------------------------------------------ #
    try:
        result = _dispatch(validated)
    except BinanceAPIError as exc:
        print(f"\n❌  Binance API Error [{exc.code}]: {exc.message}\n", file=sys.stderr)
        logger.error("BinanceAPIError: [%s] %s", exc.code, exc.message)
        sys.exit(1)
    except BinanceNetworkError as exc:
        print(f"\n❌  Network Error: {exc}\n", file=sys.stderr)
        logger.error("BinanceNetworkError: %s", exc)
        sys.exit(1)
    except Exception as exc:  # pylint: disable=broad-except
        print(f"\n❌  Unexpected error: {exc}\n", file=sys.stderr)
        logger.exception("Unexpected error during order placement")
        sys.exit(1)

    # ------------------------------------------------------------------ #
    # 4. Display response
    # ------------------------------------------------------------------ #
    _print_order_response(result)


if __name__ == "__main__":
    main()
