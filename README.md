# Binance Futures Testnet Trading Bot

A Python CLI + Web UI tool for placing **Market**, **Limit**, and **Stop-Limit** orders on the **Binance USDT-M Futures Testnet**.

Built with clean layered architecture, structured logging, input validation, robust error handling, a Flask backend bridge, and a Bloomberg-style terminal UI.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Installation](#2-installation)
3. [API Key Setup](#3-api-key-setup)
4. [Running the Web UI](#4-running-the-web-ui)
5. [CLI Usage](#5-cli-usage)
6. [Log File Examples](#6-log-file-examples)
7. [Folder Structure](#7-folder-structure)
8. [Architecture](#8-architecture)
9. [Error Handling](#9-error-handling)
10. [Extending the Bot](#10-extending-the-bot)

---

## 1. Project Overview

| Feature | Detail |
|---|---|
| Exchange | Binance USDT-M Futures **Testnet** |
| Order types | MARKET, LIMIT, STOP_LIMIT |
| Interfaces | CLI (`argparse`) + Web UI (Flask) |
| Auth | HMAC-SHA256 signed requests |
| Clock sync | Auto-syncs to Binance server time on startup (fixes `-1021`) |
| Logging | Rotating file log + console warnings |
| Validation | Full input validation before any API call |
| Secrets | Environment variables via `python-dotenv` |

---

## 2. Installation

### Prerequisites

- Python 3.10+
- `pip`

### Steps
```bash
# 1. Clone the repository
git clone https://github.com/yourname/trading-bot.git
cd trading-bot

# 2. Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate       # macOS / Linux
venv\Scripts\activate          # Windows

# 3. Install dependencies
pip install -r requirements.txt
```

---

## 3. API Key Setup

### Get Testnet Keys

1. Visit [https://testnet.binancefuture.com/](https://testnet.binancefuture.com/)
2. Log in with your GitHub account
3. Navigate to **API Management** and generate a key pair

> ⚠️ Testnet keys work **only** on the testnet — no real funds involved.

### Configure Credentials
```bash
# Copy the example file
cp .env.example .env

# Open .env and fill in your keys
nano .env
```

Your `.env` file should look like:
```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> ⚠️ Never commit your `.env` file. It is already in `.gitignore`.

---

## 4. Running the Web UI

The bot includes a Bloomberg-style terminal UI served by a Flask backend. The UI connects directly to your Python bot — no external API keys required in the browser.

### Start the server
```bash
python server.py
```

Then open your browser at:
```
http://localhost:5000
```

You will see the trading terminal with:
- Order entry form (symbol, side, type, quantity, price, stop price)
- Live validation panel mirroring `validators.py`
- Real-time order response cards (order ID, status, executed qty, avg price)
- Live activity log replicating `logs/trading_bot.log`
- Server connection status indicator (auto-pings every 10 seconds)

The server URL defaults to `http://localhost:5000` and can be changed in the UI's top config strip.

### How it works
```
Browser UI (ui/index.html)
        │
        │  POST /place-order  (JSON)
        ▼
Flask server (server.py)
        │
        │  validate → dispatch
        ▼
bot/orders.py → bot/client.py → Binance Testnet API
```

All orders go through the real Python bot logic. Responses are returned as JSON and rendered in the UI.

---

## 5. CLI Usage

The bot can also be used entirely from the command line without the UI.

### Syntax
```bash
python cli.py \
  --symbol   SYMBOL    \
  --side     BUY|SELL  \
  --type     MARKET|LIMIT|STOP_LIMIT \
  --quantity QUANTITY  \
  [--price PRICE]       \
  [--stop_price STOP_PRICE]
```

### Parameter Reference

| Parameter | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair (e.g. `BTCUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | ✅ | Order size (e.g. `0.01`) |
| `--price` | LIMIT / STOP_LIMIT | Limit / execution price |
| `--stop_price` | STOP_LIMIT | Trigger price |

### Market Order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

**Console output:**
```
Order Request
----------------------------------------
  Symbol   : BTCUSDT
  Side     : BUY
  Type     : MARKET
  Quantity : 0.01
----------------------------------------

Order Response
----------------------------------------
  Order ID     : 3837294
  Client OID   : web_abc123
  Symbol       : BTCUSDT
  Side         : BUY
  Type         : MARKET
  Status       : FILLED
  Orig Qty     : 0.01
  Executed Qty : 0.01
  Avg Price    : 43120.20
----------------------------------------

✅  Order placed successfully
```

### Limit Order
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 50000
```

### Stop-Limit Order
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \
              --quantity 0.01 --price 50000 --stop_price 49500
```

### Validation Error Example
```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01
# Missing --price

❌  ERROR: LIMIT orders require a --price argument.
```

---

## 6. Log File Examples

Logs are written to `logs/trading_bot.log` in a structured pipe-delimited format.
```
2026-03-14 12:45:00 | INFO     | bot.client           | Clock sync -- server=1741952400123 local_mid=1741952400010 offset=+113 ms
2026-03-14 12:45:00 | INFO     | bot.client           | BinanceClient initialised -- base URL: https://testnet.binancefuture.com
2026-03-14 12:45:01 | INFO     | bot.orders           | Order Request: BTCUSDT BUY MARKET qty=0.01
2026-03-14 12:45:01 | INFO     | bot.client           | Sending POST /fapi/v1/order | payload={'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.01}
2026-03-14 12:45:02 | INFO     | bot.client           | API response: {'orderId': 3837294, 'status': 'FILLED', ...}
2026-03-14 12:45:02 | INFO     | bot.orders           | API Response: orderId=3837294 status=FILLED executedQty=0.01 avgPrice=43120.2
```

**Error log example:**
```
2026-03-14 12:48:10 | ERROR    | bot.client           | Binance API error [-2010]: Account has insufficient balance for requested action.
```

> **Note on `-1021` errors:** The client automatically syncs to Binance server time on startup. If your local clock drifts mid-session, restart `server.py` or `cli.py` to re-sync.

---

## 7. Folder Structure
```
trading_bot/
│
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Binance REST API wrapper (auth, clock sync, signing, HTTP)
│   ├── orders.py            # Business logic: build payloads, call client
│   ├── validators.py        # Input validation (symbol, side, qty, price)
│   └── logging_config.py    # Rotating file + console log setup
│
├── ui/
│   └── index.html           # Bloomberg-style terminal UI (calls Flask backend)
│
├── logs/
│   └── trading_bot.log      # Auto-created on first run
│
├── cli.py                   # CLI entry point (argparse, routing, display)
├── server.py                # Flask backend — bridges UI to bot/orders.py
├── config.py                # Env var loading, constants
├── requirements.txt
├── .env.example             # Template — copy to .env with real keys
├── .gitignore
└── README.md
```

---

## 8. Architecture

The bot follows a **Layered Architecture** with two entry points — CLI and Web UI — both routing through the same service layer:
```
CLI (cli.py)          Web UI (ui/index.html)
      │                        │
      │               POST /place-order
      │                        ▼
      │               Flask server (server.py)
      │                        │
      └───────────────────────►│
                               ▼
                     bot/validators.py
                               │
                               ▼
                       bot/orders.py  (Service Layer)
                               │
                               ▼
                       bot/client.py  (API Client Layer)
                         clock sync → sign → HTTP POST
                               │
                               ▼
                  Binance Futures Testnet REST API
```

Each layer has a single responsibility and depends only on the layer below it.

---

## 9. Error Handling

| Error Type | Cause | Behaviour |
|---|---|---|
| `ValueError` | Bad input (CLI or API) | Printed to stderr / UI, exit code 1 |
| `BinanceAPIError` | API rejection (bad params, auth, etc.) | Printed with error code, exit 1 |
| `BinanceNetworkError` | Timeout / connection refused | Printed to stderr / UI, exit 1 |
| `-1021` Timestamp error | Local clock skew | Auto-corrected by clock sync on startup |
| Unexpected `Exception` | Any other runtime error | Full traceback logged, exit 1 |

All errors are logged to `logs/trading_bot.log` regardless of interface used.

---

## 10. Extending the Bot

### Adding a New Order Type

1. Add the type string to `SUPPORTED_ORDER_TYPES` in `config.py`
2. Add a `place_<type>_order()` function in `bot/orders.py`
3. Add a dispatch branch in `cli.py → _dispatch()` and `server.py → place_order()`
4. Add any new required params to `bot/validators.py`
5. Add the new type to the `<select>` in `ui/index.html`

No other files need to change — the layered design contains all modifications.

---

## Disclaimer

This bot connects to the **Binance Futures Testnet only**. No real funds are at risk. Always verify Testnet API credentials before use.