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
    order = build_order_request("BTCUSDT", "SELL", "LIMIT", "0.5", price="65000")
    assert order.price == 65000.0
    assert order.time_in_force == "GTC"


def test_limit_order_missing_price_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "LIMIT", "0.5")


def test_invalid_side_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "HOLD", "MARKET", "0.5")


def test_invalid_symbol_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTC-USDT!", "BUY", "MARKET", "0.5")


def test_non_usdt_symbol_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCBUSD", "BUY", "MARKET", "0.5")


def test_negative_quantity_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "MARKET", "-1")


def test_non_numeric_quantity_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "MARKET", "abc")


def test_stop_limit_requires_stop_price():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "STOP_LIMIT", "0.5", price="64000")


def test_stop_limit_valid():
    order = build_order_request(
        "BTCUSDT", "BUY", "STOP_LIMIT", "0.5", price="64000", stop_price="64100"
    )
    assert order.stop_price == 64100.0
