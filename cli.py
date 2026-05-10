#!/usr/bin/env python3
"""
Trading Bot CLI – Binance Futures Testnet
==========================================

Usage examples
--------------
  # Market BUY
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

  # Limit SELL
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.1 --price 3500

  # Stop-Market SELL (bonus order type)
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 58000

  # Override log level
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --log-level DEBUG

API credentials are read from environment variables:
  BINANCE_API_KEY
  BINANCE_API_SECRET

Or pass them explicitly with --api-key / --api-secret.
"""

import argparse
import logging
import os
import sys

from bot.logging_config import setup_logging
from bot.validators import validate_all
from bot.client import BinanceClient, BinanceAPIError
from bot.orders import place_order

import requests


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # --- Order parameters ---
    order_group = parser.add_argument_group("Order parameters")
    order_group.add_argument(
        "--symbol", "-s",
        required=True,
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    order_group.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    order_group.add_argument(
        "--type", "-t",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper,
        help="Order type: MARKET, LIMIT, or STOP_MARKET",
    )
    order_group.add_argument(
        "--quantity", "-q",
        required=True,
        help="Order quantity (e.g. 0.01)",
    )
    order_group.add_argument(
        "--price", "-p",
        default=None,
        help="Limit price – required for LIMIT orders",
    )
    order_group.add_argument(
        "--stop-price",
        dest="stop_price",
        default=None,
        help="Stop trigger price – required for STOP_MARKET orders",
    )

    # --- Authentication ---
    auth_group = parser.add_argument_group("Authentication (env vars preferred)")
    auth_group.add_argument(
        "--api-key",
        default=None,
        help="Binance API key (overrides BINANCE_API_KEY env var)",
    )
    auth_group.add_argument(
        "--api-secret",
        default=None,
        help="Binance API secret (overrides BINANCE_API_SECRET env var)",
    )
    auth_group.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        help="API base URL (default: Testnet)",
    )

    # --- Logging ---
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        type=str.upper,
        help="Logging verbosity (default: INFO)",
    )

    return parser


def resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """Resolve API credentials from CLI args or environment variables."""
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")

    if not api_key:
        print("ERROR: Binance API key not found.\n"
              "  Set BINANCE_API_KEY env var or pass --api-key.", file=sys.stderr)
        sys.exit(1)
    if not api_secret:
        print("ERROR: Binance API secret not found.\n"
              "  Set BINANCE_API_SECRET env var or pass --api-secret.", file=sys.stderr)
        sys.exit(1)

    return api_key, api_secret


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Logging must be set up before anything else logs
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)

    logger.info(
        "CLI invoked | symbol=%s side=%s type=%s qty=%s price=%s stop=%s",
        args.symbol, args.side, args.order_type,
        args.quantity, args.price, args.stop_price,
    )

    # --- Validate all user inputs up-front ---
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
        logger.error("Input validation failed: %s", exc)
        print(f"\n  ✗ VALIDATION ERROR: {exc}\n", file=sys.stderr)
        sys.exit(2)

    # --- Resolve credentials ---
    api_key, api_secret = resolve_credentials(args)

    # --- Initialise client ---
    client = BinanceClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=args.base_url,
    )

    # --- Place order ---
    try:
        place_order(
            client=client,
            symbol=validated["symbol"],
            side=validated["side"],
            order_type=validated["order_type"],
            quantity=validated["quantity"],
            price=validated.get("price"),
            stop_price=validated.get("stop_price"),
        )
    except BinanceAPIError as exc:
        logger.error("Order placement failed | code=%s msg=%s", exc.code, exc.message)
        sys.exit(3)
    except requests.RequestException as exc:
        logger.error("Network error: %s", exc)
        print(f"\n  ✗ NETWORK ERROR: {exc}\n", file=sys.stderr)
        sys.exit(4)
    except Exception as exc:
        logger.critical("Unhandled exception: %s", exc, exc_info=True)
        print(f"\n  ✗ UNEXPECTED ERROR: {exc}\n", file=sys.stderr)
        sys.exit(5)


if __name__ == "__main__":
    main()
