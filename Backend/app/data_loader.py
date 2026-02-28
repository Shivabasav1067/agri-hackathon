"""
Agri-Intel – data_loader.py
============================
Centralised data access layer.
• Loads mandi_data.csv once into memory.
• Provides filtered / aggregated views used by all API endpoints.
• All functions return plain Python dicts or Pandas DataFrames.
"""

import os
from pathlib import Path
from functools import lru_cache

import pandas as pd
import numpy as np

# ── Resolve dataset path relative to THIS file ────────────────────────────────
# Supports two layouts:
#   1. agri-intel-backend/mandi_data.csv   (project root)
#   2. agri-intel-backend/app/mandi_data.csv  (inside package)
_BASE_DIR  = Path(__file__).parent
_ROOT_DIR  = _BASE_DIR.parent
DATA_PATH  = _ROOT_DIR / "mandi_data.csv" if (_ROOT_DIR / "mandi_data.csv").exists() \
             else _BASE_DIR / "mandi_data.csv"


# ── Internal singleton cache (reloaded only on first call) ────────────────────
_df_cache: pd.DataFrame | None = None


def get_dataframe() -> pd.DataFrame:
    """
    Load and cache the full mandi dataset.
    Parses dates and normalises string columns once.
    """
    global _df_cache
    if _df_cache is not None:
        return _df_cache

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {DATA_PATH}. "
            "Run `python generate_dataset.py` first."
        )

    df = pd.read_csv(DATA_PATH, parse_dates=["date"])

    # Normalise text fields for case-insensitive matching
    df["crop_lower"]   = df["crop"].str.strip().str.lower()
    df["market_lower"] = df["market"].str.strip().str.lower()

    # Sort chronologically
    df.sort_values(["crop_lower", "market_lower", "date"], inplace=True)
    df.reset_index(drop=True, inplace=True)

    _df_cache = df
    return df


def list_crops() -> list[str]:
    """Return sorted list of unique crop names (original casing)."""
    df = get_dataframe()
    return sorted(df["crop"].unique().tolist())


def list_markets() -> list[str]:
    """Return sorted list of unique market names."""
    df = get_dataframe()
    return sorted(df["market"].unique().tolist())


def get_crop_history(crop: str, market: str | None = None) -> pd.DataFrame:
    """
    Return chronological price history for a crop.

    If `market` is provided, filter to that market.
    Otherwise, return the daily *average* price across all markets
    (useful for cross-market trend analysis).

    Returns DataFrame with columns: date, price, arrivals
    """
    df = get_dataframe()
    crop_lc = crop.strip().lower()
    mask = df["crop_lower"] == crop_lc

    if market:
        market_lc = market.strip().lower()
        mask &= df["market_lower"] == market_lc
        result = df.loc[mask, ["date", "price", "arrivals"]].copy()
    else:
        # Aggregate across markets
        result = (
            df.loc[mask]
            .groupby("date", as_index=False)
            .agg(price=("price", "mean"), arrivals=("arrivals", "sum"))
        )

    result.sort_values("date", inplace=True)
    result.reset_index(drop=True, inplace=True)
    return result


def get_latest_price(crop: str, market: str | None = None) -> dict | None:
    """
    Return the most recent trading record for a crop.
    If market is None, picks the market with the *most recent* record.

    Returns dict: { crop, market, date, price, arrivals } or None.
    """
    df = get_dataframe()
    crop_lc = crop.strip().lower()
    subset = df[df["crop_lower"] == crop_lc]

    if subset.empty:
        return None

    if market:
        market_lc = market.strip().lower()
        subset = subset[subset["market_lower"] == market_lc]
        if subset.empty:
            return None

    # Pick the row with the latest date; tie-break by highest arrivals
    latest = (
        subset.sort_values(["date", "arrivals"], ascending=[False, False])
        .iloc[0]
    )

    return {
        "crop":     latest["crop"],
        "market":   latest["market"],
        "date":     latest["date"].date().isoformat(),
        "price":    round(float(latest["price"]), 2),
        "arrivals": int(latest["arrivals"]),
    }


def get_recent_window(crop: str, days: int = 30, market: str | None = None) -> pd.DataFrame:
    """
    Return the last `days` trading records for a crop.
    Used by demand logic and model training warm-up.
    """
    history = get_crop_history(crop, market)
    if history.empty:
        return history
    return history.tail(days).copy()


def get_price_volatility(crop: str, window_days: int = 90) -> float:
    """
    Compute the coefficient of variation (std/mean) for price
    over the last `window_days` trading days.

    Used by the crop-suggestion endpoint to classify risk level:
      cv < 0.10  → Low
      cv < 0.25  → Medium
      cv >= 0.25 → High
    """
    recent = get_recent_window(crop, days=window_days)
    if recent.empty or len(recent) < 5:
        return 0.0

    prices = recent["price"].values
    mean   = prices.mean()
    if mean == 0:
        return 0.0

    cv = prices.std() / mean
    return round(float(cv), 4)