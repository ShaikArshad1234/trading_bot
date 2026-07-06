"""
Input validation for order parameters.

Kept independent of the CLI framework and API client so it can be
unit-tested in isolation and reused elsewhere (e.g. a future web UI).
"""

from dataclasses import dataclass
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


class ValidationError(Exception):
    """Raised when user-supplied order parameters fail validation."""


@dataclass
class OrderRequest:
    """A validated, normalized order request ready to send to the API."""

    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: str = "GTC"


def validate_symbol(symbol: str) -> str:
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol must not be empty.")
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValidationError(f"Symbol '{symbol}' contains invalid characters.")
    if not symbol.endswith("USDT"):
        # Not a hard requirement of Binance Futures, but this bot is scoped
        # to USDT-M perpetuals, so we enforce it to keep the CLI honest.
        raise ValidationError(
            f"Symbol '{symbol}' does not look like a USDT-M pair (expected e.g. BTCUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    side = (side or "").strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = (order_type or "").strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return quantity


def validate_price(price, required: bool) -> Optional[float]:
    if price is None or price == "":
        if required:
            raise ValidationError("Price is required for this order type.")
        return None
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValidationError(f"Price must be a number, got '{price}'.")
    if price <= 0:
        raise ValidationError("Price must be greater than 0.")
    return price


def build_order_request(
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None,
    time_in_force: str = "GTC",
) -> OrderRequest:
    """Validate all fields and return a normalized OrderRequest.

    Raises:
        ValidationError: if any field is invalid or inconsistent
            (e.g. LIMIT order missing a price).
    """
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    quantity = validate_quantity(quantity)

    price_required = order_type in ("LIMIT", "STOP_LIMIT")
    price = validate_price(price, required=price_required)

    stop_price_val = None
    if order_type == "STOP_LIMIT":
        stop_price_val = validate_price(stop_price, required=True)

    return OrderRequest(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price_val,
        time_in_force=time_in_force.upper() if time_in_force else "GTC",
    )
