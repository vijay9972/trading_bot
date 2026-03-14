"""
bot/validators.py
-----------------
Input validation layer for CLI arguments before any API call is made.

All validators raise ValueError with a human-readable message on failure.
Keeps validation logic decoupled from CLI parsing and business logic.
"""

import logging
import re

from config import SUPPORTED_SIDES, SUPPORTED_ORDER_TYPES

logger = logging.getLogger(__name__)

# Binance symbol format: uppercase alphanumeric, 3–12 chars (e.g. BTCUSDT)
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{3,12}$")


def validate_symbol(symbol: str) -> str:
    """
    Ensure the symbol is non-empty and matches Binance naming conventions.

    Args:
        symbol: Trading pair string, e.g. "BTCUSDT".

    Returns:
        Normalised (uppercased) symbol.

    Raises:
        ValueError: If the symbol format is invalid.
    """
    normalised = symbol.strip().upper()
    if not _SYMBOL_RE.match(normalised):
        msg = (
            f"Invalid symbol '{symbol}'. Must be 3–12 uppercase alphanumeric "
            "characters (e.g. BTCUSDT, ETHUSDT)."
        )
        logger.error(msg)
        raise ValueError(msg)
    logger.debug("Symbol validated: %s", normalised)
    return normalised


def validate_side(side: str) -> str:
    """
    Ensure the order side is BUY or SELL.

    Args:
        side: Order direction string.

    Returns:
        Normalised (uppercased) side.

    Raises:
        ValueError: If the side is not recognised.
    """
    normalised = side.strip().upper()
    if normalised not in SUPPORTED_SIDES:
        msg = (
            f"Invalid side '{side}'. Must be one of: "
            f"{', '.join(sorted(SUPPORTED_SIDES))}."
        )
        logger.error(msg)
        raise ValueError(msg)
    logger.debug("Side validated: %s", normalised)
    return normalised


def validate_order_type(order_type: str) -> str:
    """
    Ensure the order type is supported by the bot.

    Args:
        order_type: Order type string.

    Returns:
        Normalised (uppercased) order type.

    Raises:
        ValueError: If the order type is not supported.
    """
    normalised = order_type.strip().upper()
    if normalised not in SUPPORTED_ORDER_TYPES:
        msg = (
            f"Invalid order type '{order_type}'. Must be one of: "
            f"{', '.join(sorted(SUPPORTED_ORDER_TYPES))}."
        )
        logger.error(msg)
        raise ValueError(msg)
    logger.debug("Order type validated: %s", normalised)
    return normalised


def validate_quantity(quantity: float) -> float:
    """
    Ensure quantity is a positive finite number.

    Args:
        quantity: Desired order size.

    Returns:
        Validated quantity.

    Raises:
        ValueError: If quantity is non-positive or not finite.
    """
    if not isinstance(quantity, (int, float)) or quantity <= 0:
        msg = f"Invalid quantity '{quantity}'. Must be a positive number."
        logger.error(msg)
        raise ValueError(msg)
    logger.debug("Quantity validated: %s", quantity)
    return float(quantity)


def validate_limit_price(price: float | None, order_type: str) -> float | None:
    """
    Ensure a price is supplied (and positive) when the order type requires it.

    Args:
        price:      Price value from CLI (may be None for MARKET orders).
        order_type: Normalised order type string.

    Returns:
        Validated price, or None for MARKET orders.

    Raises:
        ValueError: If a LIMIT/STOP_LIMIT order is missing a price, or if the
                    price value is non-positive.
    """
    price_required_types = {"LIMIT", "STOP_LIMIT"}

    if order_type in price_required_types:
        if price is None:
            msg = f"{order_type} orders require a --price argument."
            logger.error(msg)
            raise ValueError(msg)
        if price <= 0:
            msg = f"Invalid price '{price}'. Must be a positive number."
            logger.error(msg)
            raise ValueError(msg)
        logger.debug("Limit price validated: %s", price)
        return float(price)

    return None


def validate_stop_price(stop_price: float | None, order_type: str) -> float | None:
    """
    Ensure a stop_price is supplied when the order type is STOP_LIMIT.

    Args:
        stop_price: Stop-trigger price from CLI.
        order_type: Normalised order type string.

    Returns:
        Validated stop price, or None for non-stop orders.

    Raises:
        ValueError: If a STOP_LIMIT order is missing a stop price.
    """
    if order_type == "STOP_LIMIT":
        if stop_price is None:
            msg = "STOP_LIMIT orders require a --stop_price argument."
            logger.error(msg)
            raise ValueError(msg)
        if stop_price <= 0:
            msg = f"Invalid stop_price '{stop_price}'. Must be a positive number."
            logger.error(msg)
            raise ValueError(msg)
        logger.debug("Stop price validated: %s", stop_price)
        return float(stop_price)

    return None


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> dict:
    """
    Convenience wrapper: runs all validators and returns a clean params dict.

    Returns:
        Dict of validated and normalised parameters.

    Raises:
        ValueError: On the first validation failure encountered.
    """
    validated_symbol = validate_symbol(symbol)
    validated_side = validate_side(side)
    validated_type = validate_order_type(order_type)
    validated_qty = validate_quantity(quantity)
    validated_price = validate_limit_price(price, validated_type)
    validated_stop = validate_stop_price(stop_price, validated_type)

    return {
        "symbol": validated_symbol,
        "side": validated_side,
        "order_type": validated_type,
        "quantity": validated_qty,
        "price": validated_price,
        "stop_price": validated_stop,
    }
