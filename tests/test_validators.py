import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from bot.validators import ValidationError, build_order_request


def test_valid_market_order():
    order = build_order_request("btcusdt", "buy", "market", "0.01")
    assert order.symbol == "BTCUSDT"
    assert order.side == "BUY"
    assert order.order_type == "MARKET"
    assert order.quantity == 0.01
    assert order.price is None


def test_valid_limit_order():
    order = build_order_request("ETHUSDT", "SELL", "LIMIT", "1.5", price="3000")
    assert order.order_type == "LIMIT"
    assert order.price == 3000.0


def test_limit_order_requires_price():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "LIMIT", "0.01")


def test_market_order_rejects_price():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "MARKET", "0.01", price="100")


def test_invalid_side():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "HOLD", "MARKET", "0.01")


def test_invalid_symbol():
    with pytest.raises(ValidationError):
        build_order_request("bt", "BUY", "MARKET", "0.01")


def test_invalid_quantity_non_numeric():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "MARKET", "abc")


def test_invalid_quantity_zero_or_negative():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "MARKET", "0")
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "MARKET", "-1")


def test_stop_limit_requires_both_prices():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "STOP_LIMIT", "0.01", price="100")
    order = build_order_request("BTCUSDT", "BUY", "STOP_LIMIT", "0.01", price="100", stop_price="95")
    assert order.price == 100.0
    assert order.stop_price == 95.0
