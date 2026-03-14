"""
config.py
---------
Loads environment variables for Binance Testnet API credentials.
All sensitive values must be set in a .env file — never hardcoded.
"""

import os
from dotenv import load_dotenv

load_dotenv()

BINANCE_API_KEY: str = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET: str = os.getenv("BINANCE_API_SECRET", "")

# Binance USDT-M Futures Testnet base URL
TESTNET_BASE_URL: str = "https://testnet.binancefuture.com"

# Supported constants
SUPPORTED_SIDES = {"BUY", "SELL"}
SUPPORTED_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}

if not BINANCE_API_KEY or not BINANCE_API_SECRET:
    raise EnvironmentError(
        "Missing API credentials. Please set BINANCE_API_KEY and "
        "BINANCE_API_SECRET in your .env file."
    )
