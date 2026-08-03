#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
    python cli.py --symbol BTCUSDT --side BUY --type STOP_LIMIT --quantity 0.01 \\
        --price 65000 --stop-price 64500
"""

import argparse
import logging
import sys

from bot.client import BinanceClientError, BinanceFuturesTestnetClient
from bot.logging_config import setup_logging
from bot.orders import OrderExecutionError, place_order
from bot.validators import ValidationError, build_order_request


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET / LIMIT / STOP_LIMIT orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"],
        help="Order type",
    )
    parser.add_argument("--quantity", required=True, help="Order quantity (base asset)")
    parser.add_argument("--price", default=None, help="Limit price (required for LIMIT / STOP_LIMIT)")
    parser.add_argument("--stop-price", dest="stop_price", default=None, help="Stop price (required for STOP_LIMIT)")
    parser.add_argument("--time-in-force", dest="time_in_force", default="GTC", help="Time in force (default: GTC)")
    parser.add_argument(
        "--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (file always logs DEBUG+)",
    )
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    logger = setup_logging(args.log_level)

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
        print(f"❌ Invalid input: {exc}")
        logger.error("Validation failed: %s", exc)
        return 1

    try:
        client = BinanceFuturesTestnetClient()
    except BinanceClientError as exc:
        print(f"❌ Client setup failed: {exc}")
        logger.error("Client setup failed: %s", exc)
        return 1

    try:
        place_order(client, order)
        return 0
    except OrderExecutionError:
        return 1
    except Exception as exc:  # noqa: BLE001 - final safety net
        print(f"❌ Unexpected error: {exc}")
        logging.getLogger("trading_bot").exception("Unexpected error")
        return 1


if __name__ == "__main__":
    sys.exit(main())
