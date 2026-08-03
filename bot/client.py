"""
Thin wrapper around python-binance's Client, scoped to Binance Futures
Testnet (USDT-M). Isolating this here means orders.py / cli.py never touch
the python-binance API directly, which makes the whole app easier to test
and to swap for direct REST calls later if desired.
"""

import logging
import os

from binance import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

logger = logging.getLogger("trading_bot.client")

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance client cannot be created or a call fails."""


class BinanceFuturesTestnetClient:
    """
    Wraps python-binance's Client configured for USDT-M Futures Testnet.

    Credentials are read from environment variables (or passed explicitly),
    never hard-coded, so they don't end up committed to source control.
    """

    def __init__(self, api_key: str = None, api_secret: str = None):
        self.api_key = api_key or os.getenv("BINANCE_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET")

        if not self.api_key or not self.api_secret:
            raise BinanceClientError(
                "Missing API credentials. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET environment variables (see README)."
            )

        try:
            self.client = Client(self.api_key, self.api_secret, testnet=True)
            # python-binance sets the spot testnet URL by default; futures
            # testnet uses a different host, so point FUTURES_URL there.
            self.client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
        except Exception as exc:  # noqa: BLE001 - surfaced as our own error type
            raise BinanceClientError(f"Failed to initialize Binance client: {exc}") from exc

        logger.debug("Binance Futures Testnet client initialized (base_url=%s)", FUTURES_TESTNET_BASE_URL)

    def place_order(self, **params) -> dict:
        """
        Place a futures order. `params` are passed straight through to
        python-binance's futures_create_order (symbol, side, type, quantity,
        price, timeInForce, stopPrice, etc).
        """
        logger.info("Sending order request: %s", params)
        try:
            response = self.client.futures_create_order(**params)
            logger.info("Order response received: %s", response)
            return response
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("Binance API error while placing order: %s", exc)
            raise BinanceClientError(f"Binance API error: {exc}") from exc
        except Exception as exc:  # noqa: BLE001 - network errors, timeouts, etc.
            logger.error("Network/unexpected error while placing order: %s", exc)
            raise BinanceClientError(f"Network or unexpected error: {exc}") from exc

    def get_symbol_price(self, symbol: str) -> float:
        try:
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            return float(ticker["price"])
        except (BinanceAPIException, BinanceRequestException) as exc:
            logger.error("Binance API error while fetching price: %s", exc)
            raise BinanceClientError(f"Binance API error: {exc}") from exc
