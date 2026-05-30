from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import pandas as pd

from app.core.config import get_settings
from app.core.database import get_conn, init_db
from app.services.sample_data import STOCKS, now_utc8, sample_candles


def stamp() -> str:
    return now_utc8().isoformat()


def log_sync(source: str, target: str, status: str, message: str = "") -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO source_sync_log (source, target, status, message, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (source, target, status, message, stamp()),
        )


def upsert_rows(table: str, rows: list[dict[str, Any]], columns: list[str], key_columns: list[str]) -> None:
    if not rows:
        return
    placeholders = ",".join("?" for _ in columns)
    updates = ",".join(f"{col}=excluded.{col}" for col in columns if col not in key_columns)
    sql = f"""
        INSERT INTO {table} ({",".join(columns)})
        VALUES ({placeholders})
        ON CONFLICT ({",".join(key_columns)}) DO UPDATE SET {updates}
    """
    with get_conn() as conn:
        conn.executemany(sql, [[row.get(col) for col in columns] for row in rows])


def seed_sample_data() -> None:
    init_db()
    now = stamp()
    stock_rows = [{**stock, "area": None, "list_date": None, "updated_at": now} for stock in STOCKS]
    upsert_rows(
        "stocks",
        stock_rows,
        ["ts_code", "symbol", "name", "area", "industry", "market", "list_date", "updated_at"],
        ["ts_code"],
    )
    candles = sample_candles()
    bar_rows = [
        {
            "ts_code": "600519.SH",
            "trade_date": item.time.replace("-", ""),
            "open": item.open,
            "high": item.high,
            "low": item.low,
            "close": item.close,
            "pre_close": None,
            "change": None,
            "pct_chg": None,
            "vol": item.volume,
            "amount": item.volume * item.close / 1000,
            "updated_at": now,
        }
        for item in candles
    ]
    upsert_rows(
        "daily_bars",
        bar_rows,
        ["ts_code", "trade_date", "open", "high", "low", "close", "pre_close", "change", "pct_chg", "vol", "amount", "updated_at"],
        ["ts_code", "trade_date"],
    )
    adj_rows = [
        {
            "ts_code": "600519.SH",
            "trade_date": row["trade_date"],
            "adj_factor": 1.0,
            "updated_at": now,
        }
        for row in bar_rows
    ]
    upsert_rows(
        "adj_factors",
        adj_rows,
        ["ts_code", "trade_date", "adj_factor", "updated_at"],
        ["ts_code", "trade_date"],
    )
    basic_rows = [
        {
            "ts_code": "600519.SH",
            "trade_date": row["trade_date"],
            "turnover_rate": 0.42,
            "pe_ttm": 24.6,
            "pb": 8.2,
            "ps_ttm": 12.4,
            "total_mv": 18450200,
            "circ_mv": 18450200,
            "updated_at": now,
        }
        for row in bar_rows[-80:]
    ]
    upsert_rows(
        "daily_basic",
        basic_rows,
        ["ts_code", "trade_date", "turnover_rate", "pe_ttm", "pb", "ps_ttm", "total_mv", "circ_mv", "updated_at"],
        ["ts_code", "trade_date"],
    )
    fina_rows = [
        {
            "ts_code": "600519.SH",
            "end_date": "20251231",
            "ann_date": "20260402",
            "roe": 31.4,
            "roe_dt": 31.4,
            "grossprofit_margin": 91.8,
            "netprofit_margin": 52.1,
            "or_yoy": 14.8,
            "netprofit_yoy": 15.2,
            "assets_turn": 0.56,
            "ca_turn": 0.67,
            "fa_turn": 7.5,
            "updated_at": now,
        }
    ]
    upsert_rows(
        "financial_indicators",
        fina_rows,
        ["ts_code", "end_date", "ann_date", "roe", "roe_dt", "grossprofit_margin", "netprofit_margin", "or_yoy", "netprofit_yoy", "assets_turn", "ca_turn", "fa_turn", "updated_at"],
        ["ts_code", "end_date"],
    )
    log_sync("sample-local", "seed", "ok", "Seeded local sample data")


def _df_rows(df: pd.DataFrame) -> list[dict[str, Any]]:
    if df.empty:
        return []
    clean = df.where(pd.notnull(df), None)
    return clean.to_dict(orient="records")


def sync_tushare_stock_basic() -> int:
    settings = get_settings()
    if not settings.tushare_token:
        raise RuntimeError("TUSHARE_TOKEN is not configured")
    import tushare as ts

    pro = ts.pro_api(settings.tushare_token)
    df = pro.stock_basic(exchange="", list_status="L", fields="ts_code,symbol,name,area,industry,market,list_date")
    rows = [{**row, "updated_at": stamp()} for row in _df_rows(df)]
    upsert_rows(
        "stocks",
        rows,
        ["ts_code", "symbol", "name", "area", "industry", "market", "list_date", "updated_at"],
        ["ts_code"],
    )
    log_sync("tushare", "stock_basic", "ok", f"{len(rows)} rows")
    return len(rows)


def sync_tushare_stock(ts_code: str, days: int = 720) -> dict[str, int]:
    settings = get_settings()
    if not settings.tushare_token:
        raise RuntimeError("TUSHARE_TOKEN is not configured")
    import tushare as ts

    pro = ts.pro_api(settings.tushare_token)
    end = datetime.now().strftime("%Y%m%d")
    start = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")
    now = stamp()

    with get_conn() as conn:
        for table in ("daily_bars", "daily_basic", "adj_factors", "financial_indicators", "moneyflow_daily"):
            conn.execute(f"DELETE FROM {table} WHERE ts_code = ?", (ts_code,))

    daily = pro.daily(
        ts_code=ts_code,
        start_date=start,
        end_date=end,
        fields="ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount",
    )
    bar_rows = [{**row, "updated_at": now} for row in _df_rows(daily)]
    upsert_rows(
        "daily_bars",
        bar_rows,
        ["ts_code", "trade_date", "open", "high", "low", "close", "pre_close", "change", "pct_chg", "vol", "amount", "updated_at"],
        ["ts_code", "trade_date"],
    )

    daily_basic = pro.daily_basic(
        ts_code=ts_code,
        start_date=start,
        end_date=end,
        fields="ts_code,trade_date,turnover_rate,pe_ttm,pb,ps_ttm,total_mv,circ_mv",
    )
    basic_rows = [{**row, "updated_at": now} for row in _df_rows(daily_basic)]
    upsert_rows(
        "daily_basic",
        basic_rows,
        ["ts_code", "trade_date", "turnover_rate", "pe_ttm", "pb", "ps_ttm", "total_mv", "circ_mv", "updated_at"],
        ["ts_code", "trade_date"],
    )

    adj = pro.adj_factor(ts_code=ts_code, start_date=start, end_date=end, fields="ts_code,trade_date,adj_factor")
    adj_rows = [{**row, "updated_at": now} for row in _df_rows(adj)]
    upsert_rows(
        "adj_factors",
        adj_rows,
        ["ts_code", "trade_date", "adj_factor", "updated_at"],
        ["ts_code", "trade_date"],
    )

    fina = pro.fina_indicator(
        ts_code=ts_code,
        start_date=(datetime.now() - timedelta(days=1500)).strftime("%Y%m%d"),
        end_date=end,
        fields="ts_code,end_date,ann_date,roe,roe_dt,grossprofit_margin,netprofit_margin,or_yoy,netprofit_yoy,assets_turn,ca_turn,fa_turn",
    )
    fina_rows = [{**row, "updated_at": now} for row in _df_rows(fina)]
    upsert_rows(
        "financial_indicators",
        fina_rows,
        ["ts_code", "end_date", "ann_date", "roe", "roe_dt", "grossprofit_margin", "netprofit_margin", "or_yoy", "netprofit_yoy", "assets_turn", "ca_turn", "fa_turn", "updated_at"],
        ["ts_code", "end_date"],
    )

    try:
        moneyflow = pro.moneyflow(
            ts_code=ts_code,
            start_date=start,
            end_date=end,
            fields="ts_code,trade_date,buy_lg_amount,sell_lg_amount,buy_elg_amount,sell_elg_amount,net_mf_amount",
        )
        moneyflow_rows = [{**row, "updated_at": now} for row in _df_rows(moneyflow)]
        upsert_rows(
            "moneyflow_daily",
            moneyflow_rows,
            ["ts_code", "trade_date", "buy_lg_amount", "sell_lg_amount", "buy_elg_amount", "sell_elg_amount", "net_mf_amount", "updated_at"],
            ["ts_code", "trade_date"],
        )
    except Exception:  # noqa: BLE001 - moneyflow may be permission-limited.
        moneyflow_rows = []

    result = {"daily": len(bar_rows), "daily_basic": len(basic_rows), "adj_factor": len(adj_rows), "fina_indicator": len(fina_rows), "moneyflow": len(moneyflow_rows)}
    log_sync("tushare", ts_code, "ok", str(result))
    return result


def ensure_initial_data() -> None:
    init_db()
    seed_sample_data()
    settings = get_settings()
    if not settings.tushare_token:
        return
    try:
        sync_tushare_stock_basic()
        result = sync_tushare_stock("600519.SH")
        if result["daily"] == 0:
            log_sync("tushare", "600519.SH", "degraded", "No latest daily rows; sample data remains available")
    except Exception as exc:  # noqa: BLE001 - startup should keep the app usable offline.
        log_sync("tushare", "startup", "degraded", f"{type(exc).__name__}: {exc}")
