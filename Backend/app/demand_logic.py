"""
Agri-Intel – demand_logic.py
=============================
Market demand indicator engine.

Algorithm
---------
Demand is computed from two independent signals:

Signal 1 – Supply Pressure (arrivals-based)
    Compare latest arrivals to the 30-day rolling mean.
    Low arrivals (< 0.75× mean) → supply is tight     → bullish
    High arrivals (> 1.25× mean) → supply is abundant → bearish

Signal 2 – Price Momentum (recent price direction)
    Compare latest price to 7-day rolling mean.
    Price rising (> 1.05× mean)  → demand strong  → bullish
    Price falling (< 0.95× mean) → demand weak    → bearish

Composite score
    score = (supply_score + momentum_score) / 2
    score ∈ {-1, -0.5, 0, 0.5, 1}

Mapping:
    score > 0.4  → "High"
    score < -0.4 → "Low"
    else         → "Medium"
"""

from __future__ import annotations
import pandas as pd
from app.data_loader import get_recent_window, get_latest_price


# ── Thresholds (easily tunable) ───────────────────────────────────────────────
ARRIVAL_LOW_RATIO  = 0.75   # arrivals < 75% of mean → supply tight
ARRIVAL_HIGH_RATIO = 1.25   # arrivals > 125% of mean → oversupply
PRICE_RISE_RATIO   = 1.05   # price > 105% of 7d mean → rising
PRICE_FALL_RATIO   = 0.95   # price < 95% of 7d mean  → falling


def _supply_score(arrivals_latest: float, arrivals_mean: float) -> float:
    """
    Return a supply-pressure score.
      +1.0 → very tight supply  (bullish for price / demand)
      -1.0 → oversupply         (bearish)
       0.0 → neutral
    """
    if arrivals_mean == 0:
        return 0.0
    ratio = arrivals_latest / arrivals_mean
    if ratio < ARRIVAL_LOW_RATIO:
        return 1.0
    elif ratio > ARRIVAL_HIGH_RATIO:
        return -1.0
    else:
        return 0.0


def _momentum_score(price_latest: float, price_7d_mean: float) -> float:
    """
    Return a price-momentum score.
      +1.0 → prices rising  (demand strong)
      -1.0 → prices falling (demand weak)
       0.0 → stable
    """
    if price_7d_mean == 0:
        return 0.0
    ratio = price_latest / price_7d_mean
    if ratio > PRICE_RISE_RATIO:
        return 1.0
    elif ratio < PRICE_FALL_RATIO:
        return -1.0
    else:
        return 0.0


def _score_to_level(score: float) -> str:
    if score > 0.4:
        return "High"
    elif score < -0.4:
        return "Low"
    else:
        return "Medium"


def calculate_demand(crop: str, market: str | None = None) -> dict:
    """
    Calculate the demand level for a crop.

    Returns
    -------
    dict with keys:
        demand_level    : "High" | "Medium" | "Low"
        supply_signal   : "Tight" | "Normal" | "Surplus"
        price_signal    : "Rising" | "Stable" | "Falling"
        composite_score : float in [-1, 1]
        latest_price    : float
        latest_arrivals : int
        note            : human-readable explanation
    """
    # ── Fetch recent window (last 30 trading days) ───────────────────────────
    recent = get_recent_window(crop, days=30, market=market)
    latest_rec = get_latest_price(crop, market)

    # Guard: no data
    if recent.empty or latest_rec is None:
        return {
            "demand_level":    "Medium",
            "supply_signal":   "Unknown",
            "price_signal":    "Unknown",
            "composite_score": 0.0,
            "latest_price":    None,
            "latest_arrivals": None,
            "note":            "Insufficient data for demand calculation.",
        }

    prices   = recent["price"].values.astype(float)
    arrivals = recent["arrivals"].values.astype(float)

    price_latest   = float(latest_rec["price"])
    arrival_latest = float(latest_rec["arrivals"])

    # ── Signal 1: Supply pressure ────────────────────────────────────────────
    arrivals_mean  = arrivals.mean() if len(arrivals) > 0 else arrival_latest
    sup_score      = _supply_score(arrival_latest, arrivals_mean)

    if sup_score > 0:
        supply_signal = "Tight"
    elif sup_score < 0:
        supply_signal = "Surplus"
    else:
        supply_signal = "Normal"

    # ── Signal 2: Price momentum ─────────────────────────────────────────────
    price_7d_mean = float(prices[-7:].mean()) if len(prices) >= 7 else float(prices.mean())
    mom_score     = _momentum_score(price_latest, price_7d_mean)

    if mom_score > 0:
        price_signal = "Rising"
    elif mom_score < 0:
        price_signal = "Falling"
    else:
        price_signal = "Stable"

    # ── Composite ────────────────────────────────────────────────────────────
    composite = (sup_score + mom_score) / 2.0
    level     = _score_to_level(composite)

    # ── Human-readable explanation ───────────────────────────────────────────
    notes = {
        ("Tight",   "Rising"):  "Low arrivals and rising prices signal strong buyer demand.",
        ("Tight",   "Stable"):  "Supply is tight; moderate buying activity likely.",
        ("Tight",   "Falling"): "Supply tightening but prices weakening; mixed signals.",
        ("Normal",  "Rising"):  "Prices climbing on steady supply; demand is building.",
        ("Normal",  "Stable"):  "Balanced supply and stable prices — neutral market.",
        ("Normal",  "Falling"): "Prices softening despite normal arrivals; buyers cautious.",
        ("Surplus", "Rising"):  "High arrivals but prices rising; unusual — watch closely.",
        ("Surplus", "Stable"):  "Oversupply and flat prices — weak demand environment.",
        ("Surplus", "Falling"): "Heavy arrivals driving prices down; buyer's market.",
    }
    note = notes.get(
        (supply_signal, price_signal),
        "Market conditions are mixed."
    )

    return {
        "demand_level":    level,
        "supply_signal":   supply_signal,
        "price_signal":    price_signal,
        "composite_score": round(composite, 3),
        "latest_price":    price_latest,
        "latest_arrivals": int(arrival_latest),
        "7d_avg_price":    round(price_7d_mean, 2),
        "30d_avg_arrivals":round(arrivals_mean, 0),
        "note":            note,
    }