"""
Agri-Intel – main.py
=====================
FastAPI application entry point.
"""

from __future__ import annotations
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

# ✅ FIXED IMPORTS
from app.schemas import (
    CropRequest, CropResponse,
    TodayPriceResponse,
    DemandResponse,
    PriceHistoryResponse,
    PricePredictionResponse,
    ForecastResponse,
    HealthResponse,
    CropsListResponse,
)

from app.data_loader import (
    get_dataframe,
    get_latest_price,
    get_crop_history,
    list_crops,
    list_markets,
)

from app.ml_model import (
    suggest_crop,
    predict_next_price,
    forecast_7_days,
    warm_up_models,
)

from app.demand_logic import calculate_demand


# ── Logger ─────────────────────────────────────────────
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("agri-intel")


# ═══════════════════════════════════════════════════════
# LIFESPAN
# ═══════════════════════════════════════════════════════

@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("🌱 Agri-Intel starting up…")

    df = get_dataframe()
    log.info(f"Dataset loaded: {len(df)} rows")

    log.info("Training models…")
    warm_up_models()

    log.info("✅ API Ready → http://127.0.0.1:8000/docs")
    yield
    log.info("👋 Shutting down.")


# ═══════════════════════════════════════════════════════
# APP INSTANCE
# ═══════════════════════════════════════════════════════

app = FastAPI(
    title="Agri-Intel API",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ───────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Utility ────────────────────────────────────────────

def _resolve_crop(crop_param: str) -> str:
    crop_lc = crop_param.strip().lower()
    known = {c.lower(): c for c in list_crops()}
    if crop_lc not in known:
        raise HTTPException(
            status_code=404,
            detail=f"Crop '{crop_param}' not found.",
        )
    return known[crop_lc]


# ═══════════════════════════════════════════════════════
# SYSTEM ENDPOINTS
# ═══════════════════════════════════════════════════════

@app.get("/health", response_model=HealthResponse)
def health_check():
    df = get_dataframe()
    return HealthResponse(
        status="ok",
        crops_loaded=df["crop"].nunique(),
        markets_loaded=df["market"].nunique(),
        models_trained=len(list_crops()),
    )


@app.get("/crops", response_model=CropsListResponse)
def get_crops():
    crops = list_crops()
    markets = list_markets()
    return CropsListResponse(
        crops=crops,
        markets=markets,
        total_crops=len(crops),
        total_markets=len(markets),
    )


# ═══════════════════════════════════════════════════════
# PHASE 1
# ═══════════════════════════════════════════════════════

@app.post("/predict", response_model=CropResponse)
def predict_crop(body: CropRequest):
    result = suggest_crop(soil=body.soil, rainfall=body.rainfall)
    return CropResponse(**result)


@app.get("/today-price", response_model=TodayPriceResponse)
def today_price(
    crop: str,
    market: Optional[str] = None,
):
    canonical = _resolve_crop(crop)
    record = get_latest_price(canonical, market)

    if record is None:
        raise HTTPException(status_code=404, detail="No price data found.")

    return TodayPriceResponse(**record)


@app.get("/demand", response_model=DemandResponse)
def demand_indicator(
    crop: str,
    market: Optional[str] = None,
):
    canonical = _resolve_crop(crop)
    result = calculate_demand(canonical, market)
    return DemandResponse(**result)


# ═══════════════════════════════════════════════════════
# PHASE 2
# ═══════════════════════════════════════════════════════

@app.get("/price-history", response_model=PriceHistoryResponse)
def price_history(
    crop: str,
    market: Optional[str] = None,
    days: int = 90,
):
    canonical = _resolve_crop(crop)
    history = get_crop_history(canonical, market)

    if history.empty:
        raise HTTPException(status_code=404, detail="No history found.")

    history = history.tail(days)

    return PriceHistoryResponse(
        crop=canonical,
        market=market,
        dates=history["date"].dt.strftime("%Y-%m-%d").tolist(),
        prices=history["price"].tolist(),
        min_price=float(history["price"].min()),
        max_price=float(history["price"].max()),
        avg_price=float(history["price"].mean()),
    )


@app.get("/predict-price", response_model=PricePredictionResponse)
def predict_price(crop: str):
    canonical = _resolve_crop(crop)
    result = predict_next_price(canonical)

    if result is None:
        raise HTTPException(status_code=422, detail="Insufficient data.")

    return PricePredictionResponse(**result)


# ═══════════════════════════════════════════════════════
# PHASE 3
# ═══════════════════════════════════════════════════════

@app.get("/forecast", response_model=ForecastResponse)
def forecast(crop: str):
    canonical = _resolve_crop(crop)
    result = forecast_7_days(canonical)

    if result is None:
        raise HTTPException(status_code=422, detail="Insufficient data.")

    return ForecastResponse(**result)


# ═══════════════════════════════════════════════════════
# ROOT
# ═══════════════════════════════════════════════════════

@app.get("/")
def root():
    return {
        "project": "Agri-Intel",
        "version": "1.0.0",
        "docs": "/docs",
    }