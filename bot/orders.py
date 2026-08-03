"""
Order placement logic: translates a validated OrderRequest into the
correct Binance Futures API call parameters, and formats results.
"""

import logging

from bot.client import BinanceClientError, BinanceFuturesTestnetClient
from bot.validators import OrderRequest

logger = logging.getLogger("trading_bot.orders")


class OrderExecutionError(Exception):
    """Raised when an order could not be placed."""


def _build_api_params(order: OrderRequest) -> dict:
    """Map an OrderRequest to Binance futures_create_order kwargs."""
    params = {
        "symbol": order.symbol,
        "side": order.side,
        "type": order.order_type if order.order_type != "STOP_LIMIT" else "STOP",
        "quantity": order.quantity,
    }

    if order.order_type == "LIMIT":
        params["price"] = order.price
        params["timeInForce"] = order.time_in_force

    if order.order_type == "STOP_LIMIT":
        params["price"] = order.price
        params["stopPrice"] = order.stop_price
        params["timeInForce"] = order.time_in_force

    return params


def print_order_summary(order: OrderRequest) -> None:
    print("\n=== Order Request Summary ===")
    print(f"Symbol:     {order.symbol}")
    print(f"Side:       {order.side}")
    print(f"Type:       {order.order_type}")
    print(f"Quantity:   {order.quantity}")
    if order.price is not None:
        print(f"Price:      {order.price}")
    if order.stop_price is not None:
        print(f"Stop Price: {order.stop_price}")
    print("==============================\n")


def print_order_result(response: dict) -> None:
    print("=== Order Response ===")
    print(f"Order ID:     {response.get('orderId')}")
    print(f"Status:       {response.get('status')}")
    print(f"Executed Qty: {response.get('executedQty')}")
    avg_price = response.get("avgPrice")
    if avg_price is not None:
        print(f"Avg Price:    {avg_price}")
    print("=======================\n")


def place_order(client: BinanceFuturesTestnetClient, order: OrderRequest) -> dict:
    """
    Place the given order via the Binance client and return the raw
    API response. Raises OrderExecutionError on failure.
    """
    print_order_summary(order)
    logger.info(
        "Placing %s %s order on %s: qty=%s price=%s stop_price=%s",
        order.order_type, order.side, order.symbol,
        order.quantity, order.price, order.stop_price,
    )

    params = _build_api_params(order)

    try:
        response = client.place_order(**params)
    except BinanceClientError as exc:
        print(f"❌ Order FAILED: {exc}\n")
        logger.error("Order failed: %s", exc)
        raise OrderExecutionError(str(exc)) from exc

    print_order_result(response)
    print("✅ Order placed successfully.\n")
    logger.info("Order placed successfully: orderId=%s status=%s", response.get("orderId"), response.get("status"))
    return response
