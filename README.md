# Binance Futures Testnet Trading Bot

A small, structured Python CLI application for placing **MARKET**, **LIMIT**,
and (bonus) **STOP_LIMIT** orders on **Binance Futures Testnet (USDT-M)**,
with input validation, structured logging, and clean error handling.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Binance client wrapper (testnet-scoped)
    orders.py          # order placement logic + output formatting
    validators.py       # input validation -> OrderRequest
    logging_config.py   # rotating file logger + console logger
  cli.py                # CLI entry point (argparse)
  tests/
    test_validators.py  # unit tests for validation rules
    test_orders.py       # mocked end-to-end order placement tests
  logs/
    trading_bot.log      # generated at runtime
  requirements.txt
  requirements-dev.txt
  .env.example
  README.md
```

## 1. Setup

### 1.1 Register on Binance Futures Testnet
1. Go to https://testnet.binancefuture.com
2. Log in with a GitHub account (this is how the testnet handles auth).
3. Generate an **API Key** and **API Secret** from the testnet dashboard.
4. The testnet gives you demo USDT futures balance automatically — no real funds are used.

### 1.2 Install dependencies

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
# for running the test suite as well:
pip install -r requirements-dev.txt
```

### 1.3 Configure credentials

Copy `.env.example` to `.env` and fill in your testnet keys, **or** export
them directly in your shell (the app reads them from environment variables,
never from source code):

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

> If you use a `.env` file, load it before running, e.g. with
> `export $(grep -v '^#' .env | xargs)` or a tool like `python-dotenv`.

## 2. Running the bot

### Market order (BUY)
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order (SELL)
```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

### Bonus: Stop-Limit order (BUY)
```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 \
    --price 65000 --stop-price 64500
```

### CLI options

| Flag              | Required          | Description                                  |
|-------------------|--------------------|-----------------------------------------------|
| `--symbol`        | yes                | Trading pair, e.g. `BTCUSDT`                  |
| `--side`          | yes                | `BUY` or `SELL`                               |
| `--type`          | yes                | `MARKET`, `LIMIT`, or `STOP_LIMIT`            |
| `--quantity`      | yes                | Order quantity (base asset)                   |
| `--price`         | LIMIT/STOP_LIMIT   | Limit price                                    |
| `--stop-price`    | STOP_LIMIT only    | Stop trigger price                             |
| `--time-in-force` | no (default `GTC`) | `GTC`, `IOC`, `FOK`                            |
| `--log-level`     | no (default `INFO`)| Console verbosity: `DEBUG/INFO/WARNING/ERROR`  |

On every run the CLI prints:
- an **order request summary** (symbol, side, type, quantity, price)
- the **order response** (orderId, status, executedQty, avgPrice if present)
- a clear **success (`✅`) or failure (`❌`)** message

All requests, responses, and errors are also written to `logs/trading_bot.log`
(rotates at 5MB, keeps 3 backups) at DEBUG level, while the console shows
INFO+ by default.

## 3. Running the tests

The test suite mocks the underlying `python-binance` client so it runs
without hitting the network — useful for CI and for verifying logic without
burning testnet order slots:

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

Includes:
- `test_validators.py` — valid/invalid symbol, side, type, quantity, price,
  MARKET-order-must-not-have-price, LIMIT/STOP_LIMIT-must-have-price(s).
- `test_orders.py` — full mocked MARKET and LIMIT order placement (correct
  API params sent, response parsed and printed, orderId/status logged),
  plus a simulated Binance API rejection to confirm error handling.

## 4. Error handling

The app distinguishes and handles three failure classes cleanly, each with
a distinct exit code (`1`) and a log entry:

1. **Invalid input** — caught in `validators.py` before any network call
   (bad symbol format, missing price for LIMIT, non-numeric quantity, etc).
2. **Binance API errors** — e.g. insufficient margin, invalid symbol on
   exchange, rate limits — caught around `futures_create_order` and
   re-raised as `BinanceClientError` with the original API message.
3. **Network/unexpected errors** — connection timeouts, DNS failures, etc.
   — caught by a broad `except Exception` around the API call so the CLI
   never crashes with a raw traceback for the end user.

## 5. Assumptions

- Only **USDT-M Futures** are targeted (not Coin-M or Spot).
- Credentials are supplied via environment variables, per security best
  practice — they are never hard-coded or committed.
- `python-binance`'s `Client(..., testnet=True)` is used with
  `FUTURES_URL` pointed explicitly at
  `https://testnet.binancefuture.com/fapi`, since the library's default
  testnet URL is scoped to Spot.
- `STOP_LIMIT` (bonus order type) is implemented as Binance's `STOP` order
  type with both `price` and `stopPrice` set — this is the standard mapping
  for a stop-limit order on Binance Futures.
- Quantity/price precision (step size, tick size) is assumed to be handled
  by the exchange's own order validation; the app validates only that
  values are positive numbers, not exchange-specific lot sizing.
- `GTC` (Good-Til-Canceled) is the default time-in-force for LIMIT orders,
  overridable via `--time-in-force`.

## 6. Sample log output

Example log lines produced by a successful run of each required order type
(see `logs/trading_bot.log` for the full file):

```
2026-08-03 09:52:50 | INFO | trading_bot.orders | Placing MARKET BUY order on BTCUSDT: qty=0.01 price=None stop_price=None
2026-08-03 09:52:50 | INFO | trading_bot.client | Sending order request: {'symbol': 'BTCUSDT', 'side': 'BUY', 'type': 'MARKET', 'quantity': 0.01}
2026-08-03 09:52:50 | INFO | trading_bot.client | Order response received: {'orderId': 500123456, 'status': 'FILLED', ...}
2026-08-03 09:52:50 | INFO | trading_bot.orders | Order placed successfully: orderId=500123456 status=FILLED

2026-08-03 09:52:55 | INFO | trading_bot.orders | Placing LIMIT SELL order on ETHUSDT: qty=1.5 price=3000.0 stop_price=None
2026-08-03 09:52:55 | INFO | trading_bot.client | Sending order request: {'symbol': 'ETHUSDT', 'side': 'SELL', 'type': 'LIMIT', 'quantity': 1.5, 'price': 3000.0, 'timeInForce': 'GTC'}
2026-08-03 09:52:55 | INFO | trading_bot.client | Order response received: {'orderId': 500123457, 'status': 'NEW', ...}
2026-08-03 09:52:55 | INFO | trading_bot.orders | Order placed successfully: orderId=500123457 status=NEW
```
