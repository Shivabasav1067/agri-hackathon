"""
Agri-Intel – ml_model.py
=========================
All machine-learning logic lives here.

Models
------
1. CropAdvisor
   Rule-based crop suggestion engine enriched with volatility-driven
   risk classification from real historical price data.

2. PricePredictor
   Per-crop LinearRegression model trained on lagged price features.
   Predicts the next trading day's price and returns a confidence score
   derived from the test-set R².

3. ForecastEngine
   Iterative 7-day forecast using the trained PricePredictor.
   Each prediction is fed back as a feature for the next day.

Design notes
------------ 
• Models are trained lazily on first use and cached in memory.
• Training uses a simple feature-engineering approach suited to the
  hackathon's dataset size: lagged prices (t-1, t-2, t-3, t-7) + day-of-week.
• R² is clamped to [0, 1] for clean confidence reporting.
"""

from __future__ import annotations

import math
import hashlib
from datetime import date, timedelta
from typing import NamedTuple

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score

from app.data_loader import (
    get_crop_history,
    get_price_volatility,
    list_crops,
)


# ══════════════════════════════════════════════════════════════════════════════
# 1. CROP ADVISOR
# ══════════════════════════════════════════════════════════════════════════════

# Soil-to-crop mapping: soil_type → list of suitable crops (priority order)
SOIL_CROP_MAP: dict[str, list[str]] = {
    "loamy":    ["Wheat", "Maize", "Soybean", "Groundnut", "Potato"],
    "sandy":    ["Groundnut", "Maize", "Sugarcane", "Cotton"],
    "clay":     ["Rice", "Sugarcane", "Cotton", "Soybean"],
    "alluvial": ["Rice", "Wheat", "Sugarcane", "Potato", "Onion", "Tomato"],
    "black":    ["Cotton", "Soybean", "Wheat", "Onion", "Tomato"],
    "red":      ["Groundnut", "Cotton", "Maize", "Rice"],
    "laterite": ["Rice", "Maize", "Groundnut"],
    "saline":   ["Cotton", "Sugarcane"],
    "default":  ["Wheat", "Rice", "Maize", "Soybean"],
}

# Rainfall bands → suitable crops
RAINFALL_BANDS = [
    (0,   400,  {"Cotton", "Groundnut", "Maize", "Sorghum"}),
    (400, 750,  {"Wheat", "Maize", "Groundnut", "Soybean", "Onion", "Potato"}),
    (750, 1200, {"Rice", "Sugarcane", "Maize", "Soybean", "Tomato", "Cotton"}),
    (1200, 9999, {"Rice", "Sugarcane", "Tomato"}),
]


def _rainfall_suitable_crops(rainfall_mm: float) -> set[str]:
    """Return crops suitable for the given annual rainfall."""
    for lo, hi, crops in RAINFALL_BANDS:
        if lo <= rainfall_mm < hi:
            return crops
    return set()


def _classify_risk(crop: str) -> str:
    """
    Classify risk level based on the crop's historical price volatility
    (coefficient of variation over last 90 trading days).

    cv < 0.10  → Low
    cv < 0.25  → Medium
    cv >= 0.25 → High
    """
    cv = get_price_volatility(crop, window_days=90)
    if cv < 0.10:
        return "Low"
    elif cv < 0.25:
        return "Medium"
    else:
        return "High"


def suggest_crop(soil: str, rainfall: float) -> dict:
    """
    Return the best crop recommendation + risk level.

    Algorithm:
    1. Look up soil-compatible crops.
    2. Intersect with rainfall-compatible crops.
    3. From the intersection, pick the crop with the LOWEST volatility
       (best risk-adjusted choice for the farmer).
    4. Fall back gracefully if no intersection found.
    """
    soil_key  = soil.strip().lower()
    soil_list = SOIL_CROP_MAP.get(soil_key, SOIL_CROP_MAP["default"])
    rain_set  = _rainfall_suitable_crops(rainfall)

    # Known crops in our dataset
    known = set(list_crops())

    # Filter to crops we have price data for
    candidates = [c for c in soil_list if c in known and (not rain_set or c in rain_set)]

    if not candidates:
        # Fallback: use soil list without rainfall constraint
        candidates = [c for c in soil_list if c in known]

    if not candidates:
        candidates = list(known)[:3]

    # Rank by volatility ascending (lower = safer)
    scored = [(c, get_price_volatility(c)) for c in candidates]
    scored.sort(key=lambda x: x[1])

    best_crop = scored[0][0]
    risk      = _classify_risk(best_crop)

    return {
        "recommended_crop": best_crop,
        "risk_level":       risk,
        "soil_match":       soil_key in SOIL_CROP_MAP,
        "candidate_crops":  [s[0] for s in scored],
        "volatility_score": round(scored[0][1], 4),
    }


# ══════════════════════════════════════════════════════════════════════════════
# 2. PRICE PREDICTOR
# ══════════════════════════════════════════════════════════════════════════════

class _ModelBundle(NamedTuple):
    model:   LinearRegression
    scaler:  StandardScaler
    r2:      float
    last_price: float
    last_date:  date


# Per-crop model cache: crop_lower → _ModelBundle
_model_cache: dict[str, _ModelBundle] = {}

# Minimum rows needed to train a meaningful model
MIN_TRAIN_ROWS = 60


def _build_features(prices: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    Engineer features from a price series.

    Features per sample:
        lag_1  : price t-1
        lag_2  : price t-2
        lag_3  : price t-3
        lag_7  : price t-7
        ma_7   : 7-day rolling mean ending at t-1
        ma_14  : 14-day rolling mean ending at t-1

    Target: price at t
    """
    X, y = [], []
    n = len(prices)

    for i in range(14, n):
        lag_1 = prices[i - 1]
        lag_2 = prices[i - 2]
        lag_3 = prices[i - 3]
        lag_7 = prices[i - 7]
        ma_7  = prices[i - 7 : i].mean()
        ma_14 = prices[i - 14: i].mean()

        X.append([lag_1, lag_2, lag_3, lag_7, ma_7, ma_14])
        y.append(prices[i])

    return np.array(X), np.array(y)


def _train_model(crop: str) -> _ModelBundle | None:
    """
    Train a LinearRegression model for a given crop.
    Returns None if insufficient data.
    """
    history = get_crop_history(crop)

    if len(history) < MIN_TRAIN_ROWS:
        return None

    prices = history["price"].values.astype(float)
    X, y   = _build_features(prices)

    if len(X) < 20:
        return None

    # 80/20 temporal split (no shuffle — time-series order must be preserved)
    split  = int(len(X) * 0.80)
    X_tr, X_te = X[:split], X[split:]
    y_tr, y_te = y[:split], y[split:]

    # Scale features
    scaler = StandardScaler()
    X_tr_s = scaler.fit_transform(X_tr)
    X_te_s = scaler.transform(X_te)

    model = LinearRegression()
    model.fit(X_tr_s, y_tr)

    # R² on held-out test set
    y_pred = model.predict(X_te_s)
    r2     = max(0.0, min(1.0, float(r2_score(y_te, y_pred))))

    last_row   = history.iloc[-1]
    last_price = float(last_row["price"])
    last_date  = last_row["date"].date()

    return _ModelBundle(
        model=model,
        scaler=scaler,
        r2=round(r2, 4),
        last_price=last_price,
        last_date=last_date,
    )


def _get_or_train(crop: str) -> _ModelBundle | None:
    """Return cached model or train a new one."""
    key = crop.strip().lower()
    if key not in _model_cache:
        bundle = _train_model(crop)
        if bundle is None:
            return None
        _model_cache[key] = bundle
    return _model_cache[key]


def _predict_one(crop: str) -> dict | None:
    """
    Predict the next trading day's price for a crop.

    Uses the last 14 prices from history to build the feature vector,
    then scales and passes through the trained model.
    """
    bundle = _get_or_train(crop)
    if bundle is None:
        return None

    history = get_crop_history(crop)
    prices  = history["price"].values.astype(float)

    if len(prices) < 14:
        return None

    tail = prices[-14:]
    features = np.array([[
        tail[-1],          # lag_1
        tail[-2],          # lag_2
        tail[-3],          # lag_3
        tail[-7],          # lag_7
        tail[-7:].mean(),  # ma_7
        tail.mean(),       # ma_14
    ]])

    scaled    = bundle.scaler.transform(features)
    predicted = float(bundle.model.predict(scaled)[0])
    predicted = max(predicted, 0.0)  # prices can't be negative

    next_date = bundle.last_date + timedelta(days=1)
    # Skip weekends for display (markets closed)
    while next_date.weekday() >= 5:
        next_date += timedelta(days=1)

    return {
        "predicted_price":  round(predicted, 2),
        "confidence_score": bundle.r2,
        "based_on_date":    bundle.last_date.isoformat(),
        "prediction_date":  next_date.isoformat(),
        "current_price":    round(bundle.last_price, 2),
        "price_change_pct": round((predicted - bundle.last_price) / bundle.last_price * 100, 2),
    }


def predict_next_price(crop: str) -> dict | None:
    """Public API: next-day price prediction."""
    return _predict_one(crop)


# ══════════════════════════════════════════════════════════════════════════════
# 3. 7-DAY FORECAST ENGINE
# ══════════════════════════════════════════════════════════════════════════════

def forecast_7_days(crop: str) -> dict | None:
    """
    Iterative 7-day price forecast.

    Approach:
    1. Start with the last 14 known prices.
    2. Predict day t+1, append to rolling window.
    3. Predict day t+2 using updated window — and so on for 7 days.

    Uncertainty grows with each step, so we also return a naive
    widening confidence band (± std_dev * sqrt(step)).
    """
    bundle = _get_or_train(crop)
    if bundle is None:
        return None

    history = get_crop_history(crop)
    prices  = list(history["price"].values.astype(float))

    if len(prices) < 14:
        return None

    # Compute rolling std for confidence interval widening
    recent_std = float(np.std(prices[-30:]))

    rolling = list(prices[-14:])   # mutable window
    forecast_prices = []
    forecast_dates  = []
    conf_upper      = []
    conf_lower      = []

    current_date = bundle.last_date

    for step in range(1, 8):
        # Advance date, skip weekends
        current_date += timedelta(days=1)
        while current_date.weekday() >= 5:
            current_date += timedelta(days=1)

        tail = rolling[-14:]
        features = np.array([[
            tail[-1],
            tail[-2],
            tail[-3],
            tail[-7],
            np.mean(tail[-7:]),
            np.mean(tail),
        ]])

        scaled    = bundle.scaler.transform(features)
        predicted = float(bundle.model.predict(scaled)[0])
        predicted = max(predicted, 0.0)

        # Uncertainty band widens with forecast horizon
        uncertainty = recent_std * math.sqrt(step)

        forecast_prices.append(round(predicted, 2))
        forecast_dates.append(current_date.isoformat())
        conf_upper.append(round(predicted + uncertainty, 2))
        conf_lower.append(round(max(predicted - uncertainty, 0), 2))

        rolling.append(predicted)  # feed prediction back into window

    return {
        "crop":             crop,
        "base_date":        bundle.last_date.isoformat(),
        "current_price":    round(bundle.last_price, 2),
        "forecast_dates":   forecast_dates,
        "forecast_prices":  forecast_prices,
        "confidence_upper": conf_upper,
        "confidence_lower": conf_lower,
        "model_r2":         bundle.r2,
    }


# ══════════════════════════════════════════════════════════════════════════════
# 4. WARM-UP: pre-train models for all crops at startup
# ══════════════════════════════════════════════════════════════════════════════

def warm_up_models() -> dict[str, float]:
    """
    Pre-train LinearRegression models for all crops.
    Called once at application startup to avoid first-request latency.
    Returns a dict of { crop: r2_score }.
    """
    results = {}
    for crop in list_crops():
        bundle = _get_or_train(crop)
        if bundle:
            results[crop] = bundle.r2
        else:
            results[crop] = -1.0   # insufficient data marker
    return results