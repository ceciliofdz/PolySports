"""Utilidades de formateo para la UI."""

from __future__ import annotations

from datetime import datetime, timezone


def parse_maybe_json(value):
    """Gamma a veces devuelve listas serializadas como string."""
    if value is None:
        return []
    if isinstance(value, (list, dict)):
        return value
    if isinstance(value, str):
        value = value.strip()
        if not value:
            return []
        try:
            import json

            return json.loads(value)
        except json.JSONDecodeError:
            return []
    return []


def safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def format_currency(amount_usd: float) -> str:
    if amount_usd >= 1_000_000:
        return f"${amount_usd / 1_000_000:.1f}M"
    if amount_usd >= 1_000:
        return f"${amount_usd / 1_000:.0f}K"
    return f"${amount_usd:.2f}"


def format_percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def format_relative_time(timestamp: int | float | None) -> str:
    if not timestamp:
        return "—"
    try:
        ts = float(timestamp)
        if ts > 1_000_000_000_000:
            ts /= 1000
        dt = datetime.fromtimestamp(ts, tz=timezone.utc)
        now = datetime.now(tz=timezone.utc)
        delta = now - dt
        minutes = int(delta.total_seconds() // 60)
        if minutes < 1:
            return "ahora"
        if minutes < 60:
            return f"hace {minutes}m"
        hours = minutes // 60
        if hours < 24:
            return f"hace {hours}h"
        days = hours // 24
        return f"hace {days}d"
    except (OSError, OverflowError, ValueError):
        return "—"


def shorten_wallet(wallet: str, chars: int = 6) -> str:
    if not wallet or len(wallet) < chars * 2 + 2:
        return wallet or "—"
    return f"{wallet[:chars + 2]}…{wallet[-chars:]}"
