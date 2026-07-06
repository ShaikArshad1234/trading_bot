"""
Order placement orchestration: ties together validation, the API client,
logging, and user-facing output formatting.
"""

import logging
from typing import Any, Dict

from .client import BinanceAPIError, BinanceNetworkError, FuturesTestnetClient
from .validators import OrderRequest

logger = logging.getLogger("trading_bot")


class OrderExecutionError(Exception):
    """Raised when an order could not be placed, wrapping the root cause."""


def summarize_request(order: OrderRequest) -> str:
    lines = [
        "Order Request",
        "-------------",
        f"  Symbol:     {order.symbol}",
        f"  Side:       {order.side}",
        f"  Type:       {order.order_type}",
        f"  Quantity:   {order.quantity}",
    ]
    if order.price is not None:
        lines.append(f"  Price:      {order.price}")
    if order.stop_price is not None:
        lines.append(f"  Stop Price: {order.stop_price}")
    if order.order_type in ("LIMIT", "STOP_LIMIT"):
        lines.append(f"  TIF:        {order.time_in_force}")
    return "\n".join(lines)


def summarize_response(response: Dict[str, Any]) -> str:
    order_id = response.get("orderId", "N/A")
    status = response.get("status", "N/A")
    executed_qty = response.get("executedQty", "N/A")
    avg_price = response.get("avgPrice", None)

    lines = [
        "Order Response",
        "--------------",
        f"  Order ID:      {order_id}",
        f"  Status:        {status}",
        f"  Executed Qty:  {executed_qty}",
    ]
    if avg_price not in (None, "0", "0.00", 0):
        lines.append(f"  Avg Price:     {avg_price}")
    return "\n".join(lines)


def place_order(client: FuturesTestnetClient, order: OrderRequest) -> Dict[str, Any]:
    """Place the given order via the client, with logging and error wrapping.

    Returns the raw Binance response dict on success.

    Raises:
        OrderExecutionError: wrapping the underlying API or network error.
    """
    logger.info(
        "Placing %s %s order: %s %s @ %s",
        order.order_type, order.side, order.quantity, order.symbol,
        order.price if order.price is not None else "MARKET",
    )

    try:
        response = client.place_order(
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
            stop_price=order.stop_price,
            time_in_force=order.time_in_force,
        )
    except BinanceAPIError as exc:
        logger.error("Order rejected by Binance: %s", exc)
        raise OrderExecutionError(f"Binance rejected the order: {exc.message} (code {exc.code})") from exc
    except BinanceNetworkError as exc:
        logger.error("Network failure while placing order: %s", exc)
        raise OrderExecutionError(f"Network error while placing order: {exc}") from exc

    logger.info(
        "Order accepted: orderId=%s status=%s executedQty=%s",
        response.get("orderId"), response.get("status"), response.get("executedQty"),
    )
    return response
