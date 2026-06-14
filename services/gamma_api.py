"""
Cliente Gamma API — eventos y mercados deportivos.

Base: https://gamma-api.polymarket.com
Sustituir métodos aquí si cambian endpoints o parámetros.
"""

from __future__ import annotations

import os
from typing import Any

from services.cache import MemoryCache
from services.formatters import parse_maybe_json, safe_float
from services.http_client import ApiError, get_json

GAMMA_BASE_URL = os.getenv("GAMMA_API_BASE_URL", "https://gamma-api.polymarket.com")
SPORTS_TAG_ID = os.getenv("SPORTS_TAG_ID", "1")

_cache = MemoryCache(default_ttl=int(os.getenv("CACHE_TTL_SECONDS", "90")))


def _gamma_get(path: str, params: dict[str, Any] | None = None) -> Any:
    url = f"{GAMMA_BASE_URL.rstrip('/')}/{path.lstrip('/')}"
    return get_json(url, params=params)


def get_sports_categories() -> list[dict[str, Any]]:
    """Metadatos de deportes con tag IDs para filtros."""

    def fetch():
        raw = _gamma_get("sports")
        categories = [{"id": "all", "label": "Todos los deportes", "sport": "all"}]
        seen: set[str] = set()
        for item in raw or []:
            tags = [t.strip() for t in str(item.get("tags", "")).split(",") if t.strip()]
            # Tag 1 = Sports genérico; preferimos el tag de liga/competición
            tag_id = next((t for t in tags if t != "1"), tags[0] if tags else None)
            if not tag_id or tag_id in seen:
                continue
            seen.add(tag_id)
            categories.append(
                {
                    "id": tag_id,
                    "label": (item.get("sport") or "sport").upper(),
                    "sport": item.get("sport"),
                    "image": item.get("image"),
                }
            )
        return categories

    return _cache.get_or_set("sports_categories", fetch, ttl=300)


def normalize_event(raw: dict[str, Any]) -> dict[str, Any]:
    markets = raw.get("markets") or []
    tags = raw.get("tags") or []
    tag_labels = [t.get("label", "") for t in tags if isinstance(t, dict)]
    prices = []
    if markets:
        first_prices = parse_maybe_json(markets[0].get("outcomePrices"))
        prices = [safe_float(p) for p in first_prices[:2]]

    return {
        "id": raw.get("id"),
        "title": raw.get("title") or raw.get("slug") or "Sin título",
        "slug": raw.get("slug"),
        "image": raw.get("image") or raw.get("icon"),
        "volume": safe_float(raw.get("volume")),
        "liquidity": safe_float(raw.get("liquidity")),
        "volume_24hr": safe_float(raw.get("volume24hr")),
        "active": bool(raw.get("active")),
        "closed": bool(raw.get("closed")),
        "start_date": raw.get("startDate") or raw.get("start_date"),
        "end_date": raw.get("endDate") or raw.get("end_date"),
        "markets_count": len(markets),
        "tags": tag_labels,
        "primary_tag": tag_labels[0] if tag_labels else "Sports",
        "top_prices": prices,
        "raw_markets": markets,
    }


def fetch_sports_events(
    *,
    tag_id: str | None = None,
    search: str = "",
    active_only: bool = True,
    sort_by: str = "volume",
    limit: int = 48,
) -> tuple[list[dict[str, Any]], str | None]:
    """
    Obtiene eventos deportivos con filtros.
    Retorna (eventos_normalizados, error_opcional).
    """
    params: dict[str, Any] = {
        "tag_id": tag_id or SPORTS_TAG_ID,
        "limit": limit,
        "order": sort_by if sort_by in {"volume", "liquidity", "volume_24hr"} else "volume",
        "ascending": "false",
    }
    if active_only:
        params["active"] = "true"
        params["closed"] = "false"

    cache_key = f"events:{tag_id}:{search}:{active_only}:{sort_by}:{limit}"

    def fetch():
        return _gamma_get("events", params=params)

    try:
        raw_events = _cache.get_or_set(cache_key, fetch, ttl=60)
    except ApiError as exc:
        return [], str(exc)

    events = [normalize_event(ev) for ev in raw_events or []]
    if search:
        q = search.lower().strip()
        events = [
            ev
            for ev in events
            if q in (ev.get("title") or "").lower()
            or q in (ev.get("slug") or "").lower()
            or any(q in tag.lower() for tag in ev.get("tags", []))
        ]
    return events, None


def fetch_event_by_slug(slug: str) -> tuple[dict[str, Any] | None, str | None]:
    if not slug:
        return None, "Slug de evento vacío"

    cache_key = f"event_slug:{slug}"

    def fetch():
        try:
            return _gamma_get(f"events/slug/{slug}")
        except ApiError:
            # Fallback legacy
            data = _gamma_get("events", params={"slug": slug})
            return data[0] if data else None

    try:
        raw = _cache.get_or_set(cache_key, fetch, ttl=45)
    except ApiError as exc:
        return None, str(exc)

    if not raw:
        return None, f"No se encontró el evento '{slug}'"
    return normalize_event(raw) | {"markets_detail": _normalize_markets(raw.get("markets") or [])}, None


def _normalize_markets(markets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = []
    for market in markets:
        prices = parse_maybe_json(market.get("outcomePrices"))
        outcomes = parse_maybe_json(market.get("outcomes")) or ["Yes", "No"]
        normalized.append(
            {
                "question": market.get("question") or market.get("groupItemTitle") or "Mercado",
                "condition_id": market.get("conditionId"),
                "volume": safe_float(market.get("volume")),
                "liquidity": safe_float(market.get("liquidity")),
                "active": bool(market.get("active", True)),
                "outcomes": outcomes,
                "prices": [safe_float(p) for p in prices],
                "clob_token_ids": parse_maybe_json(market.get("clobTokenIds")),
                "enable_order_book": bool(market.get("enableOrderBook")),
            }
        )
    return normalized
