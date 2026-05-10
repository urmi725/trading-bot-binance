"""
High-level order placement functions.

Sits between the CLI and the raw BinanceClient so that logic (formatting,
pretty-printing, orchestration) stays separate from transport concerns.
"""

import logging
from typing import Optional

from bot.client import BinanceClient, BinanceAPIError

logger = logging.getLogger(__name__)


def _format_order_summary(params: dict) -> str:
    """Return a human-readable single-line summary of the requested order."""
    parts = [
        f"symbol={params['symbol']}",
        f"side={params['side']}",
        f"type={params['order_type']}",
        f"qty={params['quantity']}",
    ]
    if params.get("price"):
        parts.append(f"price={params['price']}")
    if params.get("stop_price"):
        parts.append(f"stopPrice={params['stop_price']}")
    return " | ".join(parts)


def _print_response(response: dict) -> None:
    """Print the key fields from a Binance order response."""
    print("\n" + "=" * 58)
    print("  ORDER RESPONSE")
    print("=" * 58)
    fields = [
        ("Order ID",      response.get("orderId")),
        ("Client OID",    response.get("clientOrderId")),
        ("Symbol",        response.get("symbol")),
        ("Side",          response.get("side")),
        ("Type",          response.get("type")),
        ("Status",        response.get("status")),
        ("Orig. Qty",     response.get("origQty")),
        ("Executed Qty",  response.get("executedQty")),
        ("Avg. Price",    response.get("avgPrice")),
        ("Price",         response.get("price")),
        ("Stop Price",    response.get("stopPrice")),
        ("Time in Force", response.get("timeInForce")),
        ("Created (ms)",  response.get("updateTime")),
    ]
    for label, value in fields:
        if value not in (None, "", "0", "0.00000000"):
            print(f"  {label:<16}: {value}")
    print("=" * 58 + "\n")


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> dict:
    """
    Orchestrate a single order: print summary, call API, print response.

    Args:
        client:     Authenticated BinanceClient instance.
        symbol:     Trading pair, e.g. 'BTCUSDT'.
        side:       'BUY' or 'SELL'.
        order_type: 'MARKET', 'LIMIT', or 'STOP_MARKET'.
        quantity:   Order quantity string.
        price:      Limit price string (LIMIT orders only).
        stop_price: Stop trigger price (STOP_MARKET only).

    Returns:
        Raw Binance API response dict.

    Raises:
        BinanceAPIError: on API-level failures.
        requests.RequestException: on network failures.
    """
    params = {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
    }

    print("\n" + "=" * 58)
    print("  ORDER REQUEST SUMMARY")
    print("=" * 58)
    print(f"  {_format_order_summary(params)}")
    print("=" * 58)

    logger.info("Initiating order | %s", _format_order_summary(params))

    try:
        response = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except BinanceAPIError as exc:
        logger.error("Order failed | %s", exc)
        print(f"\n  ✗ ORDER FAILED: {exc.message} (code {exc.code})\n")
        raise
    except Exception as exc:
        logger.error("Unexpected error during order placement: %s", exc, exc_info=True)
        print(f"\n  ✗ UNEXPECTED ERROR: {exc}\n")
        raise

    _print_response(response)
    print(f"  ✓ Order placed successfully  (orderId={response.get('orderId')})\n")
    return response
