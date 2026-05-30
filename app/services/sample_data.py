from __future__ import annotations

from datetime import datetime, timedelta, timezone
from math import sin

from app.models.schemas import Candle, IndicatorPoint, ScoreModule


UTC8 = timezone(timedelta(hours=8))


def now_utc8() -> datetime:
    return datetime.now(tz=UTC8)


STOCKS = [
    {
        "ts_code": "600519.SH",
        "symbol": "600519",
        "name": "贵州茅台",
        "industry": "白酒",
        "market": "主板",
    },
    {
        "ts_code": "000001.SZ",
        "symbol": "000001",
        "name": "平安银行",
        "industry": "银行",
        "market": "主板",
    },
    {
        "ts_code": "300750.SZ",
        "symbol": "300750",
        "name": "宁德时代",
        "industry": "电池",
        "market": "创业板",
    },
]


def search_stocks(q: str) -> list[dict]:
    keyword = q.strip().lower()
    if not keyword:
        return STOCKS
    return [
        stock
        for stock in STOCKS
        if keyword in stock["ts_code"].lower()
        or keyword in stock["symbol"]
        or keyword in stock["name"].lower()
        or keyword in (stock.get("industry") or "").lower()
    ]


def get_stock(ts_code: str) -> dict:
    for stock in STOCKS:
        if stock["ts_code"].lower() == ts_code.lower():
            return stock
    return STOCKS[0]


def sample_candles(days: int = 180) -> list[Candle]:
    start = datetime(2025, 9, 1, tzinfo=UTC8)
    price = 1520.0
    candles: list[Candle] = []
    day = start
    while len(candles) < days:
        day += timedelta(days=1)
        if day.weekday() >= 5:
            continue
        idx = len(candles)
        drift = sin(idx / 9) * 11 + sin(idx / 27) * 19
        open_price = price + sin(idx / 5) * 7
        close = max(980, open_price + drift * 0.24 + (idx % 7 - 3) * 1.8)
        high = max(open_price, close) + 10 + abs(sin(idx / 4)) * 16
        low = min(open_price, close) - 8 - abs(sin(idx / 6)) * 12
        volume = 22_000 + (sin(idx / 8) + 1.2) * 9_000 + (idx % 11) * 650
        candles.append(
            Candle(
                time=day.strftime("%Y-%m-%d"),
                open=round(open_price, 2),
                high=round(high, 2),
                low=round(low, 2),
                close=round(close, 2),
                volume=round(volume, 2),
            )
        )
        price = close
    return candles


def moving_average(values: list[float], window: int, index: int) -> float | None:
    if index + 1 < window:
        return None
    span = values[index + 1 - window : index + 1]
    return round(sum(span) / window, 2)


def sample_technical(candles: list[Candle]) -> list[IndicatorPoint]:
    closes = [candle.close for candle in candles]
    points: list[IndicatorPoint] = []
    for idx, candle in enumerate(candles):
        points.append(
            IndicatorPoint(
                time=candle.time,
                ma5=moving_average(closes, 5, idx),
                ma10=moving_average(closes, 10, idx),
                ma20=moving_average(closes, 20, idx),
                ma60=moving_average(closes, 60, idx),
                rsi6=round(50 + sin(idx / 7) * 18, 2),
            )
        )
    return points


def sample_score_modules() -> list[ScoreModule]:
    return [
        ScoreModule(key="quality", name="基本面质量", score=28, max_score=35, explanation="ROE 与利润率较稳，现金流质量需要持续验证。"),
        ScoreModule(key="growth", name="成长性", score=14, max_score=20, explanation="收入与利润仍有韧性，但高基数阶段增速弹性有限。"),
        ScoreModule(key="valuation", name="估值吸引力", score=13, max_score=20, explanation="估值不算便宜，需要结合行业分位和增长确定性观察。"),
        ScoreModule(key="money_trend", name="资金与趋势", score=10, max_score=15, explanation="趋势结构中性偏强，短期资金连续性一般。"),
        ScoreModule(key="risk", name="风险扣分", score=-3, max_score=10, explanation="消费景气、渠道库存和估值回落是主要观察点。"),
    ]
