# Trading Bot – Binance Futures Testnet (USDT-M)

A clean, production-quality Python CLI for placing orders on Binance Futures Testnet.  
Built with a layered architecture: **validators → client → orders → CLI**.

---

## Features

| Capability | Details |
|---|---|
| Order types | `MARKET`, `LIMIT`, `STOP_MARKET` (bonus) |
| Sides | `BUY` and `SELL` |
| Validation | All inputs validated before any API call |
| Logging | Structured log file under `logs/` (DEBUG detail) + console (WARNING+) |
| Error handling | API errors, network failures, and bad input all caught & reported |
| Auth | Env vars (`BINANCE_API_KEY` / `BINANCE_API_SECRET`) or CLI flags |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (HMAC auth, request/response logging)
│   ├── orders.py          # Order orchestration and formatted output
│   ├── validators.py      # Input validation (raises ValueError on bad input)
│   └── logging_config.py  # File + console logging setup
├── cli.py                 # argparse entry point
├── logs/
│   └── trading_bot_YYYYMMDD.log   # auto-created on first run
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Python version

Requires **Python 3.10+** (uses `tuple[str, str]` syntax).

```bash
python --version   # should be 3.10 or above
```

### 2. Install dependencies

```bash
cd trading_bot
pip install -r requirements.txt
```

Only `requests` is required beyond the standard library.

### 3. Get Testnet API credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in (GitHub OAuth is easiest).
3. Navigate to **API Key** and generate a key pair.
4. Copy the **API Key** and **Secret Key**.

### 4. Set credentials

**Recommended – environment variables:**

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

On Windows (PowerShell):
```powershell
$env:BINANCE_API_KEY="your_api_key_here"
$env:BINANCE_API_SECRET="your_api_secret_here"
```

**Alternative – CLI flags** (less secure, visible in shell history):

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET ...
```

---

## How to Run

### Market BUY

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Market SELL

```bash
python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.1
```

### Limit BUY

```bash
python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 50000
```

### Limit SELL

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3500
```

### Stop-Market SELL (bonus order type)

```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000
```

### Debug logging

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG
```

---

## Example Output

```
==========================================================
  ORDER REQUEST SUMMARY
==========================================================
  symbol=BTCUSDT | side=BUY | type=MARKET | qty=0.01
==========================================================

==========================================================
  ORDER RESPONSE
==========================================================
  Order ID        : 4751823901
  Symbol          : BTCUSDT
  Side            : BUY
  Type            : MARKET
  Status          : FILLED
  Orig. Qty       : 0.01
  Executed Qty    : 0.01
  Avg. Price      : 57823.40000
==========================================================

  ✓ Order placed successfully  (orderId=4751823901)
```

---

## CLI Reference

```
usage: trading_bot [-h] --symbol SYMBOL --side {BUY,SELL}
                   --type {MARKET,LIMIT,STOP_MARKET}
                   --quantity QUANTITY
                   [--price PRICE] [--stop-price STOP_PRICE]
                   [--api-key API_KEY] [--api-secret API_SECRET]
                   [--base-url BASE_URL]
                   [--log-level {DEBUG,INFO,WARNING,ERROR}]
```

| Flag | Required | Description |
|---|---|---|
| `--symbol` / `-s` | Yes | Trading pair (e.g. `BTCUSDT`) |
| `--side` | Yes | `BUY` or `SELL` |
| `--type` / `-t` | Yes | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` / `-q` | Yes | Order quantity |
| `--price` / `-p` | LIMIT only | Limit price |
| `--stop-price` | STOP_MARKET only | Stop trigger price |
| `--api-key` | No (env preferred) | Binance API key |
| `--api-secret` | No (env preferred) | Binance API secret |
| `--base-url` | No | Override base URL (default: testnet) |
| `--log-level` | No | `DEBUG`/`INFO`/`WARNING`/`ERROR` (default: INFO) |

---

## Logging

Log files are written to `logs/trading_bot_YYYYMMDD.log` automatically.  
Each file captures:

- Every API request (params, timestamp)
- Every API response (HTTP status, raw body excerpt)
- Validation results
- All errors with full context

Console output shows only `WARNING` and above; the file always captures `DEBUG`.

---

## Error Handling

| Error type | Behaviour |
|---|---|
| Bad CLI input (missing price, invalid qty) | Validation error printed; exits with code `2` |
| Binance API error (e.g. insufficient balance) | Error code + message printed; exits with code `3` |
| Network failure (timeout, DNS error) | Network error printed; exits with code `4` |
| Unexpected exception | Critical log + message; exits with code `5` |

---

## Assumptions

1. **Testnet only** – the default base URL points to `https://testnet.binancefuture.com`. To use mainnet, pass `--base-url https://fapi.binance.com` (and accept the real-money risk).
2. **USDT-M Futures** – all endpoints target `/fapi/v1/` (USDT-margined perpetuals). Coin-margined futures use a different base path.
3. **`timeInForce=GTC`** is used for all LIMIT orders. Change `time_in_force` in `bot/orders.py` if needed.
4. **No position management** – the bot only places orders; checking open positions or PnL requires additional API calls not included here.
5. **Minimum quantity** is validated client-side at `0.0001`; the exact minimum varies by symbol (exchange info endpoint).
