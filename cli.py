#!/usr/bin/env python3
"""
CLI entry point for the Simplified Binance Futures Testnet Trading Bot.

Examples:
    # Market order
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

    # Limit order
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

    # Stop-Limit order (bonus order type)
    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 \\
        --price 64000 --stop-price 64100

Credentials are read from the BINANCE_TESTNET_API_KEY / BINANCE_TESTNET_API_SECRET
environment variables (or a .env file — see README.md), never from CLI args,
so they don't end up in shell history.
"""

import argparse
import os
import sys

from bot.client import FuturesTestnetClient, DEFAULT_BASE_URL
from bot.logging_config import setup_logging
from bot.orders import OrderExecutionError, place_order, summarize_request, summarize_response
from bot.validators import ValidationError, build_order_request

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv is optional; env vars can be set directly instead


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Place MARKET / LIMIT / STOP_LIMIT orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity (base asset units)")
    parser.add_argument("--price", default=None, help="Limit price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument("--stop-price", default=None, help="Stop trigger price (required for STOP_LIMIT)")
    parser.add_argument("--time-in-force", default="GTC", help="Time in force for LIMIT orders (default: GTC)")
    parser.add_argument(
        "--base-url", default=os.getenv("BINANCE_TESTNET_BASE_URL", DEFAULT_BASE_URL),
        help="Override API base URL (default: Binance Futures Testnet)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Validate and print the order without sending it")
    parser.add_argument("--verbose", action="store_true", help="Print DEBUG-level logs to the console too")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    logger = setup_logging(verbose=args.verbose)

    try:
        order = build_order_request(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.time_in_force,
        )
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"Invalid input: {exc}")
        return 1

    print(summarize_request(order))

    if args.dry_run:
        print("\nDry run only — no order was sent.")
        return 0

    api_key = os.getenv("BINANCE_TESTNET_API_KEY")
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET")
    if not api_key or not api_secret:
        logger.error("Missing API credentials in environment.")
        print(
            "\nMissing credentials. Set BINANCE_TESTNET_API_KEY and "
            "BINANCE_TESTNET_API_SECRET (see README.md)."
        )
        return 1

    try:
        client = FuturesTestnetClient(api_key=api_key, api_secret=api_secret, base_url=args.base_url)
        response = place_order(client, order)
    except OrderExecutionError as exc:
        print(f"\nOrder FAILED: {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001 - top-level safety net, always logged
        logger.exception("Unexpected error while placing order.")
        print(f"\nOrder FAILED (unexpected error): {exc}")
        return 1

    print()
    print(summarize_response(response))
    print("\nOrder placed SUCCESSFULLY.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
