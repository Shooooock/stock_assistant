from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]


def load_dotenv() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().lstrip("\ufeff")
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def disable_proxy_env() -> None:
    for key in (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    ):
        os.environ.pop(key, None)
    os.environ.setdefault("NO_PROXY", "*")
    os.environ.setdefault("no_proxy", "*")


def ok(name: str, message: str) -> None:
    print(f"[OK]   {name}: {message}")


def skip(name: str, message: str) -> None:
    print(f"[SKIP] {name}: {message}")


def fail(name: str, exc: BaseException) -> None:
    print(f"[FAIL] {name}: {type(exc).__name__}: {exc}")


def run_probe(name: str, fn: Callable[[], None]) -> bool:
    try:
        fn()
        return True
    except Exception as exc:  # noqa: BLE001 - probe should report every source independently.
        fail(name, exc)
        return False


def latest_open_trade_date(pro) -> str:
    today = datetime.now().strftime("%Y%m%d")
    start = (datetime.now() - timedelta(days=20)).strftime("%Y%m%d")
    cal = pro.trade_cal(
        exchange="SSE",
        start_date=start,
        end_date=today,
        is_open="1",
        fields="cal_date,is_open",
    )
    if cal.empty:
        raise RuntimeError("No open trade day returned by Tushare trade_cal")
    return str(cal["cal_date"].max())


def latest_daily_date(pro, ts_code: str) -> str:
    end = latest_open_trade_date(pro)
    start = (datetime.strptime(end, "%Y%m%d") - timedelta(days=60)).strftime("%Y%m%d")
    daily = pro.daily(ts_code=ts_code, start_date=start, end_date=end, fields="trade_date")
    if daily.empty:
        raise RuntimeError(f"No daily bars returned by Tushare for {ts_code} between {start} and {end}")
    return str(daily["trade_date"].max())


def probe_tushare() -> None:
    token = os.getenv("TUSHARE_TOKEN")
    if not token:
        skip("Tushare", "TUSHARE_TOKEN is not set. Put it in .env first.")
        return

    import tushare as ts

    pro = ts.pro_api(token)

    basics = pro.stock_basic(
        exchange="",
        list_status="L",
        fields="ts_code,symbol,name,area,industry,market,list_date",
    )
    if basics.empty:
        raise RuntimeError("stock_basic returned no rows")

    trade_date = latest_daily_date(pro, "600519.SH")
    daily = pro.daily(
        ts_code="600519.SH",
        start_date=trade_date,
        end_date=trade_date,
        fields="ts_code,trade_date,open,high,low,close,vol,amount",
    )
    daily_basic = pro.daily_basic(
        ts_code="600519.SH",
        trade_date=trade_date,
        fields="ts_code,trade_date,turnover_rate,pe_ttm,pb,total_mv,circ_mv",
    )
    fina = pro.fina_indicator(
        ts_code="600519.SH",
        start_date="20230101",
        end_date=datetime.now().strftime("%Y%m%d"),
        fields="ts_code,end_date,ann_date,roe,netprofit_margin,grossprofit_margin,or_yoy,netprofit_yoy",
    )

    ok(
        "Tushare",
        (
            f"stock_basic={len(basics)} rows, "
            f"trade_date={trade_date}, "
            f"daily={len(daily)} rows, "
            f"daily_basic={len(daily_basic)} rows, "
            f"fina_indicator={len(fina)} rows"
        ),
    )


def probe_akshare() -> None:
    import akshare as ak

    messages = []

    try:
        hist = ak.stock_zh_a_hist(
            symbol="600519",
            period="daily",
            start_date=(datetime.now() - timedelta(days=20)).strftime("%Y%m%d"),
            end_date=datetime.now().strftime("%Y%m%d"),
            adjust="qfq",
        )
        messages.append(f"eastmoney_hist={len(hist)} rows")
    except Exception as exc:  # noqa: BLE001 - keep probing fallback backends.
        messages.append(f"eastmoney_hist=degraded({type(exc).__name__})")

    index_daily = ak.stock_zh_index_daily(symbol="sh000001")
    if index_daily.empty:
        raise RuntimeError("stock_zh_index_daily returned no rows")
    messages.append(f"sina_index={len(index_daily)} rows")

    trade_dates = ak.tool_trade_date_hist_sina()
    if trade_dates.empty:
        raise RuntimeError("tool_trade_date_hist_sina returned no rows")
    messages.append(f"sina_trade_dates={len(trade_dates)} rows")

    ok("AKShare", ", ".join(messages))


def probe_baostock() -> None:
    import baostock as bs

    login = bs.login()
    try:
        if login.error_code != "0":
            raise RuntimeError(f"login failed: {login.error_code} {login.error_msg}")

        rs = bs.query_history_k_data_plus(
            "sh.600519",
            "date,code,open,high,low,close,volume,amount,turn,pctChg,peTTM,pbMRQ,psTTM",
            start_date=(datetime.now() - timedelta(days=20)).strftime("%Y-%m-%d"),
            end_date=datetime.now().strftime("%Y-%m-%d"),
            frequency="d",
            adjustflag="2",
        )
        if rs.error_code != "0":
            raise RuntimeError(f"query failed: {rs.error_code} {rs.error_msg}")

        rows = []
        while rs.next():
            rows.append(rs.get_row_data())
        if not rows:
            raise RuntimeError("query_history_k_data_plus returned no rows")

        ok("Baostock", f"history={len(rows)} rows")
    finally:
        bs.logout()


def main() -> int:
    load_dotenv()
    disable_proxy_env()
    probes = [
        ("Tushare", probe_tushare),
        ("AKShare", probe_akshare),
        ("Baostock", probe_baostock),
    ]
    results = [run_probe(name, fn) for name, fn in probes]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
