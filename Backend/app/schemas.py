"""
Agri-Intel – schemas.py
========================
Pydantic models for all API request bodies and response envelopes.
Keeps main.py clean and provides auto-generated OpenAPI documentation.
"""

from __future__ import annotations
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


# ──────────────────────────────────────────────────────────────────────────────
# REQUEST MODELS
# ──────────────────────────────────────────────────────────────────────────────

class CropRequest(BaseModel):
    """Request body for POST /predict (crop suggestion)."""
    soil: str = Field(
        ...,
        min_length=2,
        max_length=50,
        examples=["Loamy"],
        description="Soil type (e.g. Loamy, Sandy, Clay, Alluvial, Black, Red).",
    )
    rainfall: float = Field(
        ...,
        ge=0,
        le=5000,
        examples=[850.0],
        description="Annual rainfall in millimetres.",
    )

    @field_validator("soil")
    @classmethod
    def normalise_soil(cls, v: str) -> str:
        return v.strip()


# ──────────────────────────────────────────────────────────────────────────────
# RESPONSE MODELS
# ──────────────────────────────────────────────────────────────────────────────

class CropResponse(BaseModel):
    """Response for crop suggestion endpoint."""
    crop: str = Field(..., description="Recommended crop name.")
    risk_level: Literal["Low", "Medium", "High"] = Field(
        ..., description="Risk level based on historical price volatility."
    )
    candidate_crops: list[str] = Field(
        default_factory=list,
        description="All compatible crops considered, ordered by safety.",
    )
    volatility_score: float = Field(
        ..., description="Price coefficient-of-variation for the recommended crop."
    )


class TodayPriceResponse(BaseModel):
    """Response for today's mandi price."""
    crop:        str   = Field(..., description="Crop name (original casing).")
    market:      str   = Field(..., description="Market/APMC name.")
    today_price: float = Field(..., description="Latest recorded price (₹/quintal).")
    date:        str   = Field(..., description="Date of the price record (YYYY-MM-DD).")
    arrivals:    int   = Field(..., description="Arrivals volume (quintals).")


class DemandResponse(BaseModel):
    """Response for demand indicator."""
    crop:           str                       = Field(..., description="Crop name.")
    demand_level:   Literal["High", "Medium", "Low"]
    supply_signal:  str
    price_signal:   str
    composite_score:float
    latest_price:   Optional[float]
    latest_arrivals:Optional[int]
    note:           str                       = Field(..., description="Plain-English explanation.")


class PriceHistoryResponse(BaseModel):
    """Response for price history graph data."""
    crop:   str        = Field(..., description="Crop name.")
    market: Optional[str] = None
    dates:  list[str]  = Field(..., description="ISO-format date strings.")
    prices: list[float]= Field(..., description="Corresponding prices (₹/quintal).")
    min_price: float
    max_price: float
    avg_price: float


class PricePredictionResponse(BaseModel):
    """Response for next-day price prediction."""
    crop:             str   = Field(..., description="Crop name.")
    predicted_price:  float = Field(..., description="Predicted price for the next trading day.")
    confidence_score: float = Field(..., description="Model R² score (0–1).")
    current_price:    float
    price_change_pct: float = Field(..., description="Predicted % change from current price.")
    prediction_date:  str   = Field(..., description="Date of the prediction target.")
    based_on_date:    str


class ForecastResponse(BaseModel):
    """Response for 7-day forecast."""
    crop:             str         = Field(..., description="Crop name.")
    base_date:        str
    current_price:    float
    forecast_dates:   list[str]   = Field(..., description="7 forecast date strings.")
    forecast_prices:  list[float] = Field(..., description="7 forecast prices.")
    confidence_upper: list[float] = Field(..., description="Upper confidence band.")
    confidence_lower: list[float] = Field(..., description="Lower confidence band.")
    model_r2:         float


class HealthResponse(BaseModel):
    status:    str
    crops_loaded:  int
    markets_loaded:int
    models_trained:int


class CropsListResponse(BaseModel):
    crops:   list[str]
    markets: list[str]
    total_crops:   int
    total_markets: int