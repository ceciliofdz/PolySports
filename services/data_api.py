"""
Cliente Data API — trades, holders y actividad.

Base: https://data-api.polymarket.com
Sustituir aquí si cambian rutas o parámetros de ballenas.
"""

from __future__ import annotations

import os
from typing import Any

from services.cache import MemoryCache
from services.formatters import format_currency, format_relative_time, safe_float, shorten_wallet
from services.http_client import ApiError, get_json

DATA_BASE_URL = os.getenv("DATA_API_BASE_URL", "https://data-api.polymarket.com")
DEFAULT_MIN_TRADE_USD = float(os.getenv("MIN_WHALE_TRADE_USD", "5000"))

_cache = MemoryCache(default_ttl=30)


def _data_get(path: str, params: dict[str, Any] | None = None) -> Any:
    url = f"{DATA_BASE_URL.rstrip('/')}/{path.lstrip('/')}"
    return get_json(url, params=params)


def normalize_trade(raw: dict[str, Any]) -> dict[str, Any]:
    size = safe_float(raw.get("size"))
    price = safe_float(raw.get("price"))
    cash_value = size * price if price <= 1 else size
    wallet = raw.get("proxyWallet") or ""
    display_name = raw.get("name") or raw.get("pseudonym") or shorten_wallet(wallet)

    return {
        "side": raw.get("side", "—"),
        "outcome": raw.get("outcome", "—"),
        "size": size,
        "price": price,
        "cash_value": cash_value,
        "cash_value_fmt": format_currency(cash_value),
        "title": raw.get("title") or raw.get("eventSlug") or "—",
        "event_slug": raw.get("eventSlug"),
        "market_slug": raw.get("slug"),
        "wallet": wallet,
        "wallet_short": shorten_wallet(wallet),
        "trader": display_name,
        "timestamp": raw.get("timestamp"),
        "time_ago": format_relative_time(raw.get("timestamp")),
        "icon": raw.get("icon"),
        "condition_id": raw.get("conditionId"),
        "transaction_hash": raw.get("transactionHash"),
    }


def fetch_whale_trades(
    *,
    min_cash_usd: float = DEFAULT_MIN_TRADE_USD,
    limit: int = 25,
    market: str | None = None,
    event_id: int | str | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    params: dict[str, Any] = {
        "limit": limit,
        "filterType": "CASH",
        "filterAmount": min_cash_usd,
    }
    if market:
        params["market"] = market
    if event_id:
        params["eventId"] = event_id

    cache_key = f"whale_trades:{min_cash_usd}:{limit}:{market}:{event_id}"

    def fetch():
        return _data_get("trades", params=params)

    try:
        raw = _cache.get_or_set(cache_key, fetch, ttl=25)
    except ApiError as exc:
        return [], str(exc)

    trades = [normalize_trade(t) for t in raw or []]
    trades.sort(key=lambda t: safe_float(t.get("cash_value")), reverse=True)
    return trades, None


def fetch_top_holders(
    condition_id: str,
    *,
    limit: int = 10,
    min_amount: float = 10_000,
) -> tuple[list[dict[str, Any]], str | None]:
    if not condition_id:
        return [], "condition_id requerido"

    cache_key = f"holders:{condition_id}:{limit}"

    def fetch():
        return _data_get("holders", params={"market": condition_id, "limit": limit})

    try:
        raw = _cache.get_or_set(cache_key, fetch, ttl=60)
    except ApiError as exc:
        return [], str(exc)

    holders: list[dict[str, Any]] = []
    for token_group in raw or []:
        for holder in token_group.get("holders") or []:
            amount = safe_float(holder.get("amount"))
            if amount < min_amount:
                continue
            wallet = holder.get("proxyWallet") or ""
            holders.append(
                {
                    "wallet": wallet,
                    "wallet_short": shorten_wallet(wallet),
                    "trader": holder.get("name") or holder.get("pseudonym") or shorten_wallet(wallet),
                    "amount": amount,
                    "amount_fmt": format_currency(amount),
                    "outcome_index": holder.get("outcomeIndex"),
                }
            )
    holders.sort(key=lambda h: h["amount"], reverse=True)
    return holders[:limit], None
