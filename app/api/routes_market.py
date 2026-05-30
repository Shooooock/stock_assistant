from __future__ import annotations

from fastapi import APIRouter

from app.models.schemas import CandleResponse, TechnicalResponse
from app.services.market_service import get_candles, get_technical_points
from app.services.sample_data import now_utc8


router = APIRouter(prefix="/market", tags=["market"])


@router.get("/{ts_code}/candles", response_model=CandleResponse)
def candles(
    ts_code: str,
    period: str = "daily",
    adjust: str = "qfq",
    start: str | None = None,
    end: str | None = None,
) -> dict:
    candle_data = get_candles(ts_code, period, adjust, start, end)
    return {
        "ts_code": ts_code,
        "period": period,
        "adjust": adjust,
        "candles": candle_data,
        "source": "sqlite",
        "updated_at": now_utc8(),
    }


@router.get("/{ts_code}/technical", response_model=TechnicalResponse)
def technical(ts_code: str, indicators: str = "ma,rsi") -> dict:
    candle_data = get_candles(ts_code, "daily", "qfq")
    return {
        "ts_code": ts_code,
        "points": get_technical_points(candle_data),
        "source": "sqlite",
        "updated_at": now_utc8(),
    }
