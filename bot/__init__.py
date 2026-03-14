"""
bot package
-----------
Exposes the public API for the trading bot modules.
"""

from bot.client import BinanceClient, BinanceAPIError, BinanceNetworkError
from bot.orders import place_market_order, place_limit_order, place_stop_limit_order
from bot.validators import validate_all
from bot.logging_config import setup_logging

__all__ = [
    "BinanceClient",
    "BinanceAPIError",
    "BinanceNetworkError",
    "place_market_order",
    "place_limit_order",
    "place_stop_limit_order",
    "validate_all",
    "setup_logging",
]
