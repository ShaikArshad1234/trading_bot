# Example log output

`trading_bot_example.log` was produced by running one MARKET order and one
LIMIT order through the real CLI (`cli.py`) end-to-end, using the actual
signing/request/response code paths in `bot/client.py`. Because this
sandbox has no outbound network access to `testnet.binancefuture.com`,
the requests were sent to a local mock server
(`tests/mock_binance_server.py`) that speaks the same Binance Futures
response shape, purely so the full pipeline (validation -> signed request
-> logging -> response parsing) could be exercised and verified.

When you run the bot yourself against the real testnet with your own API
key/secret, `logs/trading_bot.log` will contain the equivalent entries,
just with real order IDs and fill data from Binance.
