from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SourceStamp(BaseModel):
    source: str
    updated_at: datetime


class StockSearchItem(BaseModel):
    ts_code: str
    symbol: str
    name: str
    industry: str | None = None
    market: str | None = None


class StockOverview(StockSearchItem):
    latest_price: float
    change_pct: float
    market_cap: float | None = None
    pe_ttm: float | None = None
    pb: float | None = None
    roe: float | None = None
    revenue_yoy: float | None = None
    netprofit_yoy: float | None = None
    score: int
    source: str
    updated_at: datetime


class Candle(BaseModel):
    time: str
    open: float
    high: float
    low: float
    close: float
    volume: float


class CandleResponse(BaseModel):
    ts_code: str
    period: Literal["daily", "weekly", "monthly"] = "daily"
    adjust: Literal["none", "qfq", "hfq"] = "qfq"
    candles: list[Candle]
    source: str
    updated_at: datetime


class IndicatorPoint(BaseModel):
    time: str
    ma5: float | None = None
    ma10: float | None = None
    ma20: float | None = None
    ma60: float | None = None
    rsi6: float | None = None


class TechnicalResponse(BaseModel):
    ts_code: str
    points: list[IndicatorPoint]
    source: str
    updated_at: datetime


class WatchlistRequest(BaseModel):
    ts_code: str


class SyncResponse(BaseModel):
    ts_code: str
    status: str
    result: dict[str, int] | None = None
    message: str | None = None
    source: str
    updated_at: datetime


class ScoreModule(BaseModel):
    key: str
    name: str
    score: float
    max_score: float
    explanation: str


class ScoreResponse(BaseModel):
    ts_code: str
    total: int = Field(ge=0, le=100)
    grade: str
    modules: list[ScoreModule]
    top_strengths: list[str]
    top_risks: list[str]
    source: str
    updated_at: datetime
