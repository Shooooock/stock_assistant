from __future__ import annotations

from app.core.database import get_conn
from app.services.sample_data import now_utc8


def search_stocks(q: str) -> list[dict]:
    keyword = f"%{q.strip()}%"
    with get_conn() as conn:
        if q.strip():
            rows = conn.execute(
                """
                SELECT ts_code, symbol, name, industry, market
                FROM stocks
                WHERE ts_code LIKE ? OR symbol LIKE ? OR name LIKE ? OR industry LIKE ?
                ORDER BY CASE WHEN ts_code = ? OR symbol = ? THEN 0 ELSE 1 END, ts_code
                LIMIT 20
                """,
                (keyword, keyword, keyword, keyword, q.strip(), q.strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT ts_code, symbol, name, industry, market FROM stocks ORDER BY ts_code LIMIT 20"
            ).fetchall()
    return [dict(row) for row in rows]


def get_stock_overview(ts_code: str) -> dict:
    with get_conn() as conn:
        stock = conn.execute(
            "SELECT ts_code, symbol, name, industry, market FROM stocks WHERE ts_code = ?",
            (ts_code,),
        ).fetchone()
        if not stock:
            stock = conn.execute(
                "SELECT ts_code, symbol, name, industry, market FROM stocks WHERE ts_code LIKE ? LIMIT 1",
                (f"%{ts_code[:6]}%",),
            ).fetchone()
        latest = conn.execute(
            """
            SELECT b.*
            FROM daily_bars b
            WHERE b.ts_code = ?
            ORDER BY b.trade_date DESC
            LIMIT 1
            """,
            (ts_code,),
        ).fetchone()
        latest_basic = conn.execute(
            """
            SELECT pe_ttm, pb, ps_ttm, total_mv, trade_date
            FROM daily_basic
            WHERE ts_code = ?
            ORDER BY trade_date DESC
            LIMIT 1
            """,
            (ts_code,),
        ).fetchone()
        previous = conn.execute(
            """
            SELECT close FROM daily_bars
            WHERE ts_code = ?
            ORDER BY trade_date DESC
            LIMIT 1 OFFSET 1
            """,
            (ts_code,),
        ).fetchone()
        fina = conn.execute(
            """
            SELECT roe, or_yoy, netprofit_yoy
            FROM financial_indicators
            WHERE ts_code = ?
            ORDER BY end_date DESC
            LIMIT 1
            """,
            (ts_code,),
        ).fetchone()
        updated = conn.execute(
            "SELECT MAX(updated_at) AS updated_at FROM daily_bars WHERE ts_code = ?",
            (ts_code,),
        ).fetchone()

    stock_data = dict(stock) if stock else {"ts_code": ts_code, "symbol": ts_code[:6], "name": ts_code, "industry": None, "market": None}
    close = float(latest["close"]) if latest and latest["close"] is not None else 0.0
    prev_close = float(previous["close"]) if previous and previous["close"] is not None else None
    change_pct = ((close - prev_close) / prev_close * 100) if prev_close else float(latest["pct_chg"] or 0 if latest else 0)
    return {
        **stock_data,
        "latest_price": round(close, 2),
        "change_pct": round(change_pct, 2),
        "market_cap": round(float(latest_basic["total_mv"]) / 10000, 2) if latest_basic and latest_basic["total_mv"] else None,
        "pe_ttm": round(float(latest_basic["pe_ttm"]), 2) if latest_basic and latest_basic["pe_ttm"] is not None else None,
        "pb": round(float(latest_basic["pb"]), 2) if latest_basic and latest_basic["pb"] is not None else None,
        "roe": round(float(fina["roe"]), 2) if fina and fina["roe"] is not None else None,
        "revenue_yoy": round(float(fina["or_yoy"]), 2) if fina and fina["or_yoy"] is not None else None,
        "netprofit_yoy": round(float(fina["netprofit_yoy"]), 2) if fina and fina["netprofit_yoy"] is not None else None,
        "score": 72,
        "source": "sqlite",
        "updated_at": updated["updated_at"] if updated and updated["updated_at"] else now_utc8(),
    }


def get_watchlist() -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT s.ts_code, s.symbol, s.name, s.industry, s.market
            FROM watchlist w
            JOIN stocks s ON s.ts_code = w.ts_code
            ORDER BY w.created_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def add_watchlist(ts_code: str) -> None:
    with get_conn() as conn:
        conn.execute("INSERT OR IGNORE INTO watchlist (ts_code, created_at) VALUES (?, ?)", (ts_code, now_utc8().isoformat()))


def remove_watchlist(ts_code: str) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM watchlist WHERE ts_code = ?", (ts_code,))
