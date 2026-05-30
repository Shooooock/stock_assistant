from __future__ import annotations

import math

import pandas as pd

from app.core.database import get_conn
from app.models.schemas import Candle
from app.services.sample_data import sample_technical


def _format_date(raw: str) -> str:
    return f"{raw[:4]}-{raw[4:6]}-{raw[6:8]}"


def _adjust_prices(df: pd.DataFrame, adjust: str) -> pd.DataFrame:
    if df.empty or adjust == "none" or "adj_factor" not in df:
        return df
    df = df.dropna(subset=["adj_factor"]).copy()
    if df.empty:
        return df
    factors = df["adj_factor"].dropna()
    if factors.empty:
        return df
    if adjust == "qfq":
        base = factors.iloc[-1]
        multiplier = df["adj_factor"] / base
    elif adjust == "hfq":
        base = factors.iloc[0]
        multiplier = df["adj_factor"] / base
    else:
        return df
    for col in ["open", "high", "low", "close"]:
        df[col] = df[col] * multiplier
    return df


def _aggregate(df: pd.DataFrame, period: str) -> pd.DataFrame:
    if period == "daily" or df.empty:
        return df
    frame = df.copy()
    frame["dt"] = pd.to_datetime(frame["trade_date"])
    rule = "W-FRI" if period == "weekly" else "ME"
    grouped = frame.set_index("dt").resample(rule)
    result = grouped.agg(
        {
            "trade_date": "last",
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "vol": "sum",
        }
    ).dropna(subset=["trade_date", "open", "close"])
    return result.reset_index(drop=True)


def get_candles(ts_code: str, period: str = "daily", adjust: str = "qfq", start: str | None = None, end: str | None = None) -> list[Candle]:
    conditions = ["b.ts_code = ?"]
    params: list[str] = [ts_code]
    if start:
        conditions.append("b.trade_date >= ?")
        params.append(start.replace("-", ""))
    if end:
        conditions.append("b.trade_date <= ?")
        params.append(end.replace("-", ""))
    where = " AND ".join(conditions)
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT b.trade_date, b.open, b.high, b.low, b.close, b.vol, a.adj_factor
            FROM daily_bars b
            LEFT JOIN adj_factors a ON a.ts_code = b.ts_code AND a.trade_date = b.trade_date
            WHERE {where}
            ORDER BY b.trade_date ASC
            """,
            params,
        ).fetchall()
    df = pd.DataFrame([dict(row) for row in rows])
    if df.empty:
        return []
    numeric_cols = ["open", "high", "low", "close", "vol"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["open", "high", "low", "close"])
    df = _adjust_prices(df, adjust)
    if df.empty:
        return []
    df = _aggregate(df, period)
    df = df.dropna(subset=["open", "high", "low", "close"])
    candles = []
    for row in df.to_dict(orient="records"):
        values = [row["open"], row["high"], row["low"], row["close"]]
        if not all(isinstance(value, (int, float)) and math.isfinite(float(value)) for value in values):
            continue
        candles.append(
            Candle(
                time=_format_date(str(row["trade_date"])),
                open=round(float(row["open"]), 2),
                high=round(float(row["high"]), 2),
                low=round(float(row["low"]), 2),
                close=round(float(row["close"]), 2),
                volume=round(float(row.get("vol") or 0), 2),
            )
        )
    return candles


def get_technical_points(candles: list[Candle]) -> list[dict]:
    return [point.model_dump() for point in sample_technical(candles)]
