from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.core.config import ROOT_DIR


DB_PATH = ROOT_DIR / "data" / "daily_stock.sqlite"


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS stocks (
                ts_code TEXT PRIMARY KEY,
                symbol TEXT NOT NULL,
                name TEXT NOT NULL,
                area TEXT,
                industry TEXT,
                market TEXT,
                list_date TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS daily_bars (
                ts_code TEXT NOT NULL,
                trade_date TEXT NOT NULL,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                pre_close REAL,
                change REAL,
                pct_chg REAL,
                vol REAL,
                amount REAL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (ts_code, trade_date)
            );

            CREATE TABLE IF NOT EXISTS daily_basic (
                ts_code TEXT NOT NULL,
                trade_date TEXT NOT NULL,
                turnover_rate REAL,
                pe_ttm REAL,
                pb REAL,
                ps_ttm REAL,
                total_mv REAL,
                circ_mv REAL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (ts_code, trade_date)
            );

            CREATE TABLE IF NOT EXISTS adj_factors (
                ts_code TEXT NOT NULL,
                trade_date TEXT NOT NULL,
                adj_factor REAL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (ts_code, trade_date)
            );

            CREATE TABLE IF NOT EXISTS financial_indicators (
                ts_code TEXT NOT NULL,
                end_date TEXT NOT NULL,
                ann_date TEXT,
                roe REAL,
                roe_dt REAL,
                grossprofit_margin REAL,
                netprofit_margin REAL,
                or_yoy REAL,
                netprofit_yoy REAL,
                assets_turn REAL,
                ca_turn REAL,
                fa_turn REAL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (ts_code, end_date)
            );

            CREATE TABLE IF NOT EXISTS moneyflow_daily (
                ts_code TEXT NOT NULL,
                trade_date TEXT NOT NULL,
                buy_lg_amount REAL,
                sell_lg_amount REAL,
                buy_elg_amount REAL,
                sell_elg_amount REAL,
                net_mf_amount REAL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (ts_code, trade_date)
            );

            CREATE TABLE IF NOT EXISTS watchlist (
                ts_code TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS source_sync_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                message TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS industry_valuation_cache (
                industry TEXT NOT NULL,
                trade_date TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                source TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (industry, trade_date)
            );

            CREATE TABLE IF NOT EXISTS research_consensus_cache (
                ts_code TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                source TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (ts_code)
            );
            """
        )
        for table, column, ddl in (
            ("financial_indicators", "roe_dt", "REAL"),
            ("financial_indicators", "assets_turn", "REAL"),
            ("financial_indicators", "ca_turn", "REAL"),
            ("financial_indicators", "fa_turn", "REAL"),
        ):
            cols = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
            if column not in cols:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def db_exists_with_data() -> bool:
    if not Path(DB_PATH).exists():
        return False
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM daily_bars").fetchone()[0]
        return count > 0
