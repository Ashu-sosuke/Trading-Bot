"""
Integration-style tests that mock the underlying python-binance Client so
the full request/response/logging path is exercised without needing real
network access to Binance Futures Testnet.
"""

import os
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from bot.client import BinanceFuturesTestnetClient
from bot.orders import place_order
from bot.validators import build_order_request


@pytest.fixture
def mock_client():
    """A BinanceFuturesTestnetClient with the inner python-binance Client mocked out."""
    with patch("bot.client.Client") as MockClient:
        instance = MagicMock()
        MockClient.return_value = instance
        client = BinanceFuturesTestnetClient(api_key="fake_key", api_secret="fake_secret")
        yield client, instance


def test_place_market_order(mock_client, capsys):
    client, inner = mock_client
    inner.futures_create_order.return_value = {
        "orderId": 100001,
        "status": "FILLED",
        "executedQty": "0.01",
        "avgPrice": "58234.10",
        "symbol": "BTCUSDT",
        "side": "BUY",
        "type": "MARKET",
    }

    order = build_order_request("BTCUSDT", "BUY", "MARKET", "0.01")
    response = place_order(client, order)

    inner.futures_create_order.assert_called_once_with(
        symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.01
    )
    assert response["status"] == "FILLED"
    captured = capsys.readouterr()
    assert "Order placed successfully" in captured.out
    assert "100001" in captured.out


def test_place_limit_order(mock_client, capsys):
    client, inner = mock_client
    inner.futures_create_order.return_value = {
        "orderId": 100002,
        "status": "NEW",
        "executedQty": "0.00",
        "symbol": "ETHUSDT",
        "side": "SELL",
        "type": "LIMIT",
    }

    order = build_order_request("ETHUSDT", "SELL", "LIMIT", "1.5", price="3000")
    response = place_order(client, order)

    inner.futures_create_order.assert_called_once_with(
        symbol="ETHUSDT", side="SELL", type="LIMIT", quantity=1.5,
        price=3000.0, timeInForce="GTC",
    )
    assert response["status"] == "NEW"
    captured = capsys.readouterr()
    assert "Order placed successfully" in captured.out
    assert "100002" in captured.out


def test_place_order_api_error_raises(mock_client, capsys):
    from binance.exceptions import BinanceAPIException

    client, inner = mock_client

    fake_response = MagicMock()
    fake_response.text = '{"code":-2010,"msg":"Account has insufficient balance"}'
    inner.futures_create_order.side_effect = BinanceAPIException(
        fake_response, 400, fake_response.text
    )

    order = build_order_request("BTCUSDT", "BUY", "MARKET", "0.01")

    from bot.orders import OrderExecutionError
    with pytest.raises(OrderExecutionError):
        place_order(client, order)

    captured = capsys.readouterr()
    assert "Order FAILED" in captured.out
