"""
Dashboard Polymarket — mercados deportivos y actividad de ballenas.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from services.data_api import fetch_whale_trades
from services.gamma_api import fetch_event_by_slug, fetch_sports_events, get_sports_categories
from services.whales import analyze_event_whales

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-change-me")


def _query_bool(name: str, default: bool = True) -> bool:
    value = request.args.get(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


@app.route("/")
def index():
    tag_id = request.args.get("sport", "all")
    search = request.args.get("q", "").strip()
    active_only = _query_bool("active", True)
    sort_by = request.args.get("sort", "volume")

    events, events_error = fetch_sports_events(
        tag_id=None if tag_id == "all" else tag_id,
        search=search,
        active_only=active_only,
        sort_by=sort_by,
    )
    whale_trades, whales_error = fetch_whale_trades(limit=20)
    categories = get_sports_categories()

    return render_template(
        "index.html",
        events=events,
        events_error=events_error,
        whale_trades=whale_trades,
        whales_error=whales_error,
        categories=categories,
        filters={
            "q": search,
            "sport": tag_id,
            "active": active_only,
            "sort": sort_by,
        },
    )


@app.route("/event/<slug>")
def event_detail(slug: str):
    event, error = fetch_event_by_slug(slug)
    whale_analysis = analyze_event_whales(slug) if event else None
    return render_template(
        "event_detail.html",
        event=event,
        error=error,
        whale_analysis=whale_analysis,
    )


@app.route("/api/events")
def api_events():
    tag_id = request.args.get("sport", "all")
    events, error = fetch_sports_events(
        tag_id=None if tag_id == "all" else tag_id,
        search=request.args.get("q", "").strip(),
        active_only=_query_bool("active", True),
        sort_by=request.args.get("sort", "volume"),
        limit=int(request.args.get("limit", "48")),
    )
    return jsonify({"events": events, "error": error})


@app.route("/api/whales")
def api_whales():
    min_cash = float(request.args.get("min_cash", os.getenv("MIN_WHALE_TRADE_USD", "5000")))
    trades, error = fetch_whale_trades(min_cash_usd=min_cash, limit=int(request.args.get("limit", "20")))
    return jsonify({"trades": trades, "error": error})


@app.route("/api/event/<slug>/whales", methods=["GET", "POST"])
def api_event_whales(slug: str):
    payload = request.get_json(silent=True) or {}
    result = analyze_event_whales(
        slug,
        min_order_size_usd=float(payload.get("min_order", request.args.get("min_order", 5000))),
        min_trade_size_usd=float(payload.get("min_trade", request.args.get("min_trade", 5000))),
        min_whale_position_size=float(payload.get("min_position", request.args.get("min_position", 20000))),
    )
    return jsonify(result)


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", code=404, message="Página no encontrada"), 404


@app.errorhandler(500)
def server_error(_error):
    return render_template("error.html", code=500, message="Error interno del servidor"), 500


if __name__ == "__main__":
    app.run(
        debug=os.getenv("FLASK_DEBUG", "true").lower() == "true",
        host=os.getenv("FLASK_HOST", "0.0.0.0"),
        port=int(os.getenv("FLASK_PORT", "5000")),
    )
