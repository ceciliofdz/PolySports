"""
Lógica de detección de ballenas por evento.
Combina Data API (trades/holders) y opcionalmente CLOB order book.
"""

from __future__ import annotations

import os
from typing import Any

from services.data_api import fetch_top_holders, fetch_whale_trades
from services.formatters import format_currency, safe_float
from services.gamma_api import fetch_event_by_slug
from services.http_client import ApiError, get_json

CLOB_BASE_URL = os.getenv("CLOB_API_BASE_URL", "https://clob.polymarket.com")
DEFAULT_MIN_ORDER = float(os.getenv("MIN_WHALE_ORDER_USD", "5000"))
DEFAULT_MIN_TRADE = float(os.getenv("MIN_WHALE_TRADE_USD", "5000"))
DEFAULT_MIN_POSITION = float(os.getenv("MIN_WHALE_POSITION_USD", "20000"))
MAX_MARKETS_TO_ANALYZE = int(os.getenv("MAX_MARKETS_TO_ANALYZE", "8"))
MAX_FINDINGS = int(os.getenv("MAX_WHALE_FINDINGS", "40"))


def _fetch_order_book_whale_orders(
    token_id: str,
    side_label: str,
    *,
    min_order_size_usd: float,
) -> list[dict[str, Any]]:
    orders: list[dict[str, Any]] = []
    try:
        book = get_json(f"{CLOB_BASE_URL}/book", params={"token_id": token_id}, timeout=10)
    except ApiError:
        return orders

    for bid in book.get("bids") or []:
        size = safe_float(bid.get("size"))
        price = safe_float(bid.get("price"))
        if size >= min_order_size_usd:
            orders.append(
                {
                    "type": "ORDER",
                    "action": "BID",
                    "side": side_label,
                    "size": size,
                    "size_fmt": format_currency(size),
                    "price": price,
                }
            )
    for ask in book.get("asks") or []:
        size = safe_float(ask.get("size"))
        price = safe_float(ask.get("price"))
        if size >= min_order_size_usd:
            orders.append(
                {
                    "type": "ORDER",
                    "action": "ASK",
                    "side": side_label,
                    "size": size,
                    "size_fmt": format_currency(size),
                    "price": price,
                }
            )
    return orders


def analyze_event_whales(
    slug: str,
    *,
    min_order_size_usd: float = DEFAULT_MIN_ORDER,
    min_trade_size_usd: float = DEFAULT_MIN_TRADE,
    min_whale_position_size: float = DEFAULT_MIN_POSITION,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "event_title": "",
        "event_slug": slug,
        "is_active": False,
        "markets": [],
        "whale_findings": [],
        "errors": [],
    }

    event, error = fetch_event_by_slug(slug)
    if error or not event:
        result["errors"].append(error or "Evento no encontrado")
        return result

    result["event_title"] = event.get("title", slug)
    result["is_active"] = event.get("active", False)

    markets = (event.get("markets_detail") or [])[:MAX_MARKETS_TO_ANALYZE]
    if len(event.get("markets_detail") or []) > MAX_MARKETS_TO_ANALYZE:
        result["errors"].append(
            f"Analizando los primeros {MAX_MARKETS_TO_ANALYZE} mercados por rendimiento"
        )

    for market in markets:
        market_result = {
            "question": market.get("question"),
            "whale_orders": [],
            "whale_trades": [],
            "whale_holders": [],
            "notes": [],
        }

        if not market.get("enable_order_book"):
            market_result["notes"].append("Order book no habilitado")

        token_ids = market.get("clob_token_ids") or []
        if len(token_ids) >= 2:
            for token_id, label in zip(token_ids[:2], ["YES", "NO"]):
                market_result["whale_orders"].extend(
                    _fetch_order_book_whale_orders(
                        token_id,
                        label,
                        min_order_size_usd=min_order_size_usd,
                    )
                )

        condition_id = market.get("condition_id")
        if condition_id:
            trades, trade_err = fetch_whale_trades(
                min_cash_usd=min_trade_size_usd,
                limit=30,
                market=condition_id,
            )
            if trade_err:
                market_result["notes"].append(trade_err)
            else:
                market_result["whale_trades"] = trades[:15]

            holders, holder_err = fetch_top_holders(
                condition_id,
                limit=10,
                min_amount=min_whale_position_size,
            )
            if holder_err:
                market_result["notes"].append(holder_err)
            else:
                market_result["whale_holders"] = holders

        # Consolidar hallazgos globales
        for order in market_result["whale_orders"]:
            result["whale_findings"].append(
                {
                    "market": market_result["question"],
                    "type": "ORDER",
                    "label": f"{'COMPRA' if order['action'] == 'BID' else 'VENTA'} {order['side']}",
                    "size": order["size"],
                    "size_fmt": order["size_fmt"],
                    "price": order.get("price"),
                }
            )
        for trade in market_result["whale_trades"]:
            result["whale_findings"].append(
                {
                    "market": market_result["question"],
                    "type": "TRADE",
                    "label": f"{trade['side']} {trade['outcome']}",
                    "size": trade.get("cash_value", trade.get("size")),
                    "size_fmt": trade.get("cash_value_fmt"),
                    "price": trade.get("price"),
                    "wallet": trade.get("wallet_short"),
                    "trader": trade.get("trader"),
                }
            )
        for holder in market_result["whale_holders"]:
            result["whale_findings"].append(
                {
                    "market": market_result["question"],
                    "type": "HOLDER",
                    "label": f"POSICIÓN #{holder.get('outcome_index', '?')}",
                    "size": holder["amount"],
                    "size_fmt": holder["amount_fmt"],
                    "wallet": holder.get("wallet_short"),
                    "trader": holder.get("trader"),
                }
            )

        result["markets"].append(market_result)

    result["whale_findings"].sort(key=lambda x: safe_float(x.get("size")), reverse=True)
    result["whale_findings"] = result["whale_findings"][:MAX_FINDINGS]
    return result
