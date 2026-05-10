"""
Input validation for trading bot CLI parameters.
All validation raises ValueError with a human-readable message on failure.
"""

import logging
from decimal import Decimal, InvalidOperation
from typing import Optional

logger = logging.getLogger(__name__)

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}
MIN_QUANTITY = Decimal("0.0001")


def validate_symbol(symbol: str) -> str:
    """Normalise and validate a trading symbol."""
    if not symbol or not isinstance(symbol, str):
        raise ValueError("Symbol must be a non-empty string.")
    normalised = symbol.strip().upper()
    if not normalised.isalnum():
        raise ValueError(f"Symbol '{symbol}' contains invalid characters. Example: BTCUSDT")
    logger.debug("Symbol validated: %s", normalised)
    return normalised


def validate_side(side: str) -> str:
    """Validate order side."""
    if not side:
        raise ValueError("Side is required.")
    normalised = side.strip().upper()
    if normalised not in VALID_SIDES:
        raise ValueError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    logger.debug("Side validated: %s", normalised)
    return normalised


def validate_order_type(order_type: str) -> str:
    """Validate order type."""
    if not order_type:
        raise ValueError("Order type is required.")
    normalised = order_type.strip().upper()
    if normalised not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    logger.debug("Order type validated: %s", normalised)
    return normalised


def validate_quantity(quantity: str) -> str:
    """Validate and return quantity as a clean string suitable for the API."""
    if not quantity:
        raise ValueError("Quantity is required.")
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    if qty < MIN_QUANTITY:
        raise ValueError(f"Quantity {qty} is below the minimum allowed ({MIN_QUANTITY}).")
    result = f"{qty:.8f}".rstrip("0").rstrip(".")
    logger.debug("Quantity validated: %s -> %s", quantity, result)
    return result


def validate_price(price: Optional[str], order_type: str) -> Optional[str]:
    """
    Validate price.
    - For LIMIT / STOP_MARKET orders price is required.
    - For MARKET orders price must not be supplied.
    """
    needs_price = order_type in {"LIMIT", "STOP_MARKET"}

    if needs_price:
        if not price:
            raise ValueError(f"Price is required for {order_type} orders.")
        try:
            p = Decimal(str(price))
        except InvalidOperation:
            raise ValueError(f"Price '{price}' is not a valid number.")
        if p <= 0:
            raise ValueError(f"Price must be positive, got {p}.")
        result = f"{p:.8f}".rstrip("0").rstrip(".")
        logger.debug("Price validated: %s -> %s", price, result)
        return result

    if price:
        raise ValueError("Price must not be provided for MARKET orders.")
    return None


def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[str]:
    """Validate stop price for STOP_MARKET orders."""
    if order_type != "STOP_MARKET":
        return None
    if not stop_price:
        raise ValueError("--stop-price is required for STOP_MARKET orders.")
    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"Stop price must be positive, got {sp}.")
    result = f"{sp:.8f}".rstrip("0").rstrip(".")
    logger.debug("Stop price validated: %s -> %s", stop_price, result)
    return result


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> dict:
    """
    Run all validations and return a clean params dict.

    Raises:
        ValueError: if any parameter is invalid.
    """
    validated_type = validate_order_type(order_type)
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validated_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, validated_type),
        "stop_price": validate_stop_price(stop_price, validated_type),
    }
