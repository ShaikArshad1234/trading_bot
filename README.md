# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, well-structured Python CLI tool for placing MARKET, LIMIT, and
STOP_LIMIT orders on the Binance Futures Testnet, with input validation,
structured logging, and clean error handling.

## Project structure

```
trading_bot/
  bot/
    __init__.py
    client.py          # Signed REST client for Binance Futures Testnet
    orders.py           # Order placement orchestration + output formatting
    validators.py        # Input validation / normalization (framework-agnostic)
    logging_config.py    # Rotating file + console logging setup
  tests/
    test_validators.py       # Unit tests for validation logic
    mock_binance_server.py   # Local mock server used only for offline demos
  logs/
    trading_bot.log           # Generated at runtime
    example_run/               # Sample log output (see its own README)
  cli.py                # CLI entry point (argparse)
  requirements.txt
  .env.example
  README.md
```

`client.py` (API layer) is fully decoupled from `cli.py` (command layer):
the client knows nothing about argparse, and the CLI knows nothing about
HMAC signing — they only talk through the `OrderRequest` dataclass and
plain dict responses.

## Setup

### 1. Get Binance Futures Testnet credentials
1. Go to https://testnet.binancefuture.com and log in (GitHub login).
2. Open **API Key** in the account menu and generate an HMAC key/secret pair.
3. Fund your testnet futures wallet using the testnet faucet if needed.

### 2. Install dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure credentials
```bash
cp .env.example .env
# then edit .env and fill in your key/secret
```
Credentials are read from environment variables
(`BINANCE_TESTNET_API_KEY`, `BINANCE_TESTNET_API_SECRET`) via `python-dotenv`,
never passed as CLI arguments, so they never land in shell history or
process listings.

## Usage

```bash
# Market order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit order
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

# Stop-Limit order (bonus order type)
python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT \
    --quantity 0.01 --price 64000 --stop-price 64100

# Validate input and preview the order without sending it
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --dry-run

# Verbose mode: also print DEBUG-level request/response logs to console
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --verbose
```

### CLI options

| Flag | Required | Notes |
|---|---|---|
| `--symbol` | yes | e.g. `BTCUSDT`. Must be a USDT-M pair. |
| `--side` | yes | `BUY` or `SELL` (case-insensitive) |
| `--type` | yes | `MARKET`, `LIMIT`, or `STOP_LIMIT` |
| `--quantity` | yes | Positive number |
| `--price` | for LIMIT/STOP_LIMIT | Positive number |
| `--stop-price` | for STOP_LIMIT | Positive number, trigger price |
| `--time-in-force` | no | Default `GTC` |
| `--base-url` | no | Override API base URL (used for local testing) |
| `--dry-run` | no | Validate and print the request only; sends nothing |
| `--verbose` | no | Echo DEBUG logs to console as well as the log file |

### Sample output

```
Order Request
-------------
  Symbol:     BTCUSDT
  Side:       BUY
  Type:       MARKET
  Quantity:   0.01

Order Response
--------------
  Order ID:      1001
  Status:        FILLED
  Executed Qty:  0.01
  Avg Price:     65123.40

Order placed SUCCESSFULLY.
```

On failure (invalid input, rejected order, or network issue) the CLI
prints a clear `Invalid input: ...` or `Order FAILED: ...` message and
exits with a non-zero status code; full detail always goes to
`logs/trading_bot.log`.

## Logging

All API requests, responses, and errors are logged to
`logs/trading_bot.log` (rotated at 5 MB, 3 backups kept). The console
only shows INFO-and-above messages by default (`--verbose` adds DEBUG).
This keeps day-to-day usage quiet while still capturing everything
needed to debug an issue after the fact.

Example log entries produced by a real MARKET + LIMIT order run are in
`logs/example_run/` (see that folder's README for how they were
generated in this environment).

## Testing

```bash
pip install pytest
pytest tests/ -v
```

`tests/test_validators.py` covers valid/invalid orders for all three
order types (missing price, bad symbol, negative quantity, etc.).

`tests/mock_binance_server.py` is a tiny local HTTP server that mimics
the shape of Binance's `/fapi/v1/order` response. It's a development
convenience for exercising the full CLI → client → logging pipeline
without needing live network access or funds; it is **not** used by
the bot itself and has no bearing on real trading behavior. Run it in
one terminal and point the CLI at it with `--base-url http://127.0.0.1:8899`
in another to see the full request/response cycle offline.

## Assumptions

- Scoped to USDT-M perpetual futures, so symbols are expected to end in
  `USDT` (e.g. `BTCUSDT`).
- `STOP_LIMIT` is implemented as Binance's `STOP` order type (a stop
  order with a limit price), which is the closest bonus order type
  available on Futures.
- Quantity precision / minimum notional rules (e.g. `LOT_SIZE`,
  `MIN_NOTIONAL`) are enforced by Binance itself; the client surfaces
  Binance's rejection message rather than duplicating each symbol's
  exchange-info filters client-side. This keeps the validator logic
  correct across all symbols without hardcoding filter tables that can
  go stale.
- Default `timeInForce` for LIMIT/STOP_LIMIT orders is `GTC`.
- Credentials are read from environment variables / `.env`, never from
  CLI flags, for basic operational security.

## Bonus implemented

- **Third order type**: `STOP_LIMIT` (mapped to Binance's `STOP` type).
- **Dry-run mode** and **verbose logging flag** for a smoother CLI UX.
