from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from typing import Any

import pandas as pd

from app.core.config import get_settings
from app.core.database import get_conn
from app.services.sample_data import now_utc8
from app.services.stock_service import get_stock_overview


def _rows(df: pd.DataFrame, limit: int = 8) -> list[dict[str, Any]]:
    if df is None or df.empty:
        return []
    clean = df.where(pd.notnull(df), None)
    return clean.head(limit).to_dict(orient="records")


def _pro():
    settings = get_settings()
    if not settings.tushare_token:
        raise RuntimeError("TUSHARE_TOKEN is not configured")
    import tushare as ts

    return ts.pro_api(settings.tushare_token)


def financial_statements(ts_code: str) -> dict:
    pro = _pro()
    end = datetime.now().strftime("%Y%m%d")
    start = (datetime.now() - timedelta(days=1500)).strftime("%Y%m%d")
    income = pro.income(
        ts_code=ts_code,
        start_date=start,
        end_date=end,
        fields="ts_code,ann_date,f_ann_date,end_date,report_type,total_revenue,revenue,total_cogs,operate_profit,total_profit,n_income,n_income_attr_p,basic_eps,diluted_eps",
    )
    balance = pro.balancesheet(
        ts_code=ts_code,
        start_date=start,
        end_date=end,
        fields="ts_code,ann_date,f_ann_date,end_date,report_type,total_assets,total_liab,total_hldr_eqy_exc_min_int,total_cur_assets,total_cur_liab,money_cap,accounts_receiv,inventories,fix_assets",
    )
    cashflow = pro.cashflow(
        ts_code=ts_code,
        start_date=start,
        end_date=end,
        fields="ts_code,ann_date,f_ann_date,end_date,report_type,n_cashflow_act,n_cashflow_inv_act,n_cash_flows_fnc_act,c_cash_equ_end_period,free_cashflow",
    )
    return {
        "ts_code": ts_code,
        "income": _rows(income),
        "balance_sheet": _rows(balance),
        "cashflow": _rows(cashflow),
        "source": "tushare",
        "updated_at": now_utc8(),
    }


def financial_quality(ts_code: str) -> dict:
    pro = _pro()
    end = datetime.now().strftime("%Y%m%d")
    start = (datetime.now() - timedelta(days=1500)).strftime("%Y%m%d")
    fina = pro.fina_indicator(
        ts_code=ts_code,
        start_date=start,
        end_date=end,
        fields="ts_code,end_date,ann_date,roe,roe_dt,profit_dedt,dt_netprofit_yoy,ocfps,ocf_yoy,ocf_to_or,assets_turn,netprofit_margin,grossprofit_margin",
    )
    income = pro.income(
        ts_code=ts_code,
        start_date=start,
        end_date=end,
        fields="ts_code,end_date,ann_date,n_income_attr_p",
    )
    cashflow = pro.cashflow(
        ts_code=ts_code,
        start_date=start,
        end_date=end,
        fields="ts_code,end_date,ann_date,n_cashflow_act,free_cashflow",
    )
    latest = _rows(fina, 1)
    latest_income = _rows(income, 1)
    latest_cashflow = _rows(cashflow, 1)
    base = latest[0] if latest else {}
    netprofit = (latest_income[0] or {}).get("n_income_attr_p") if latest_income else None
    ocf = (latest_cashflow[0] or {}).get("n_cashflow_act") if latest_cashflow else None
    profit_dedt = base.get("profit_dedt")
    ocf_to_netprofit = float(ocf) / float(netprofit) if ocf and netprofit else None
    deducted_ratio = float(profit_dedt) / float(netprofit) if profit_dedt and netprofit else None
    return {
        "ts_code": ts_code,
        "latest": {
            **base,
            "n_income_attr_p": netprofit,
            "n_cashflow_act": ocf,
            "ocf_to_netprofit": ocf_to_netprofit,
            "deducted_profit_ratio": deducted_ratio,
        },
        "history": _rows(fina, 8),
        "reasoning": [
            "扣非净利润用于观察利润是否来自主营业务，扣非占归母净利润比例越高，利润质量通常越扎实。",
            "经营现金流/净利润用于观察利润含金量，长期大于 1 通常更稳；低于 0.8 需要警惕回款或收入质量。",
            "这些指标不能单季孤立判断，要看多年趋势和行业阶段。",
        ],
        "source": "tushare",
        "updated_at": now_utc8(),
    }


def valuation_percentiles(ts_code: str) -> dict:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT trade_date, pe_ttm, pb, ps_ttm
            FROM daily_basic
            WHERE ts_code = ?
            ORDER BY trade_date ASC
            """,
            (ts_code,),
        ).fetchall()
    data = [dict(row) for row in rows]
    result = {}
    for key in ("pe_ttm", "pb", "ps_ttm"):
        values = [float(row[key]) for row in data if row.get(key) is not None]
        current = values[-1] if values else None
        percentile = (sum(1 for value in values if value <= current) / len(values) * 100) if values and current is not None else None
        result[key] = {
            "current": current,
            "percentile": percentile,
            "sample_size": len(values),
            "min": min(values) if values else None,
            "median": float(pd.Series(values).median()) if values else None,
            "max": max(values) if values else None,
        }
    return {
        "ts_code": ts_code,
        "items": result,
        "reasoning": [
            "历史分位表示当前估值处于自身历史样本的什么位置。",
            "分位低不一定代表可以买，可能是盈利预期下修；分位高也不一定马上下跌，可能是质量溢价。",
            "第一版使用本地已同步样本，样本越长越有参考意义。",
        ],
        "source": "sqlite",
        "updated_at": now_utc8(),
    }


def industry_compare(ts_code: str) -> dict:
    overview = get_stock_overview(ts_code)
    industry = overview.get("industry")
    trade_date = None
    with get_conn() as conn:
        latest = conn.execute("SELECT MAX(trade_date) AS trade_date FROM daily_basic WHERE ts_code = ?", (ts_code,)).fetchone()
        trade_date = latest["trade_date"] if latest else None
        peers = conn.execute(
            "SELECT ts_code, symbol, name, industry FROM stocks WHERE industry = ? LIMIT 200",
            (industry,),
        ).fetchall() if industry else []
    peer_codes = {row["ts_code"]: dict(row) for row in peers}
    if not trade_date or not peer_codes:
        return {"ts_code": ts_code, "industry": industry, "peers": [], "percentiles": {}, "source": "sqlite", "updated_at": now_utc8()}
    cache_key = (industry, trade_date)
    with get_conn() as conn:
        cached = conn.execute(
            "SELECT payload_json, source, updated_at FROM industry_valuation_cache WHERE industry = ? AND trade_date = ?",
            cache_key,
        ).fetchone()
    if cached:
        payload = json.loads(cached["payload_json"])
        merged = payload.get("peers", [])
        cache_status = f"hit:{cached['updated_at']}"
    else:
        try:
            pro = _pro()
            daily = pro.daily_basic(trade_date=trade_date, fields="ts_code,trade_date,pe_ttm,pb,ps_ttm,total_mv")
            merged = []
            for row in _rows(daily, 10000):
                if row["ts_code"] in peer_codes:
                    merged.append({**peer_codes[row["ts_code"]], **row})
            with get_conn() as conn:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO industry_valuation_cache
                    (industry, trade_date, payload_json, source, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (industry, trade_date, json.dumps({"peers": merged}, ensure_ascii=False), "tushare+sqlite", now_utc8()),
                )
            cache_status = "miss:refreshed"
        except Exception:
            merged = []
            cache_status = "miss:fetch_failed"
    current = next((row for row in merged if row["ts_code"] == ts_code), None)
    percentiles = {}
    for key in ("pe_ttm", "pb", "ps_ttm"):
        values = [float(row[key]) for row in merged if row.get(key) is not None]
        cur = float(current[key]) if current and current.get(key) is not None else None
        percentiles[key] = (sum(1 for value in values if value <= cur) / len(values) * 100) if values and cur is not None else None
    return {
        "ts_code": ts_code,
        "industry": industry,
        "trade_date": trade_date,
        "current": current,
        "peers": sorted(merged, key=lambda row: row.get("total_mv") or 0, reverse=True)[:30],
        "percentiles": percentiles,
        "cache_status": cache_status,
        "reasoning": [
            "行业对比用于回答：同一个行业里，它的估值和规模大概处于什么位置。",
            "这里只比较同一 Tushare 行业标签，仍需警惕商业模式差异。",
            "行业同业估值已写入本地缓存；同一行业同一交易日再次查看时优先读 SQLite，减少接口请求。",
        ],
        "source": "tushare+sqlite",
        "updated_at": now_utc8(),
    }


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)) and not pd.isna(value):
        return float(value)
    text = str(value).strip().replace(",", "")
    if text in {"", "-", "--", "nan", "None"}:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    return float(match.group()) if match else None


def research_reports(ts_code: str) -> dict:
    symbol = ts_code.split(".")[0]
    try:
        import akshare as ak

        df = ak.stock_research_report_em(symbol=symbol)
        records = _rows(df, 30)
        return {
            "ts_code": ts_code,
            "reports": records,
            "reasoning": [
                "研报盈利预测可作为市场一致预期的近似来源，但它不是事实。",
                "重点看 EPS 预测、预测 PE、机构数量和报告日期，观察预期是否上修或下修。",
            ],
            "source": "akshare-eastmoney",
            "updated_at": now_utc8(),
        }
    except Exception as exc:  # noqa: BLE001
        return {"ts_code": ts_code, "reports": [], "message": f"{type(exc).__name__}: {exc}", "source": "akshare-eastmoney", "updated_at": now_utc8()}


def research_consensus(ts_code: str, force_refresh: bool = False) -> dict:
    today = now_utc8().date().isoformat()
    if not force_refresh:
        with get_conn() as conn:
            cached = conn.execute(
                "SELECT payload_json, source, updated_at FROM research_consensus_cache WHERE ts_code = ?",
                (ts_code,),
            ).fetchone()
        if cached and str(cached["updated_at"]).startswith(today):
            payload = json.loads(cached["payload_json"])
            payload["cache_status"] = f"hit:{cached['updated_at']}"
            return payload

    reports_payload = research_reports(ts_code)
    reports = reports_payload.get("reports", [])
    yearly: dict[str, dict[str, list[float]]] = {}
    ratings: dict[str, int] = {}
    institutions = set()
    latest_report_date = None

    for row in reports:
        institution = row.get("机构") or row.get("机构名称")
        if institution:
            institutions.add(str(institution))
        rating = row.get("东财评级") or row.get("评级")
        if rating:
            ratings[str(rating)] = ratings.get(str(rating), 0) + 1
        report_date = row.get("日期") or row.get("报告日期")
        if report_date and (latest_report_date is None or str(report_date) > str(latest_report_date)):
            latest_report_date = str(report_date)
        for key, value in row.items():
            match = re.match(r"(20\d{2})-盈利预测-(收益|市盈率)", str(key))
            if not match:
                continue
            year, metric = match.groups()
            bucket = yearly.setdefault(year, {"eps": [], "pe": []})
            number = _to_float(value)
            if number is None:
                continue
            if metric == "收益":
                bucket["eps"].append(number)
            elif metric == "市盈率":
                bucket["pe"].append(number)

    estimates = []
    for year, values in sorted(yearly.items()):
        eps = values["eps"]
        pe = values["pe"]
        estimates.append(
            {
                "year": year,
                "institution_count": max(len(eps), len(pe)),
                "avg_eps": round(sum(eps) / len(eps), 4) if eps else None,
                "min_eps": min(eps) if eps else None,
                "max_eps": max(eps) if eps else None,
                "avg_pe": round(sum(pe) / len(pe), 2) if pe else None,
                "min_pe": min(pe) if pe else None,
                "max_pe": max(pe) if pe else None,
            }
        )

    updated_at = now_utc8().isoformat()
    payload = {
        "ts_code": ts_code,
        "estimates": estimates,
        "institution_count": len(institutions),
        "report_count": len(reports),
        "latest_report_date": latest_report_date,
        "rating_distribution": ratings,
        "reasoning": [
            "一致预期第一版来自东方财富研报表中的机构预测字段，按年份聚合 EPS 和预测 PE。",
            "它反映的是卖方机构的当前预期，不是公司承诺，也不是未来事实。",
            "学习时重点看：参与机构数是否足够、预测 EPS 是上修还是下修、预测 PE 与公司自身历史分位是否匹配。",
        ],
        "source": reports_payload.get("source", "akshare-eastmoney"),
        "updated_at": updated_at,
        "cache_status": "miss:refreshed",
    }
    with get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO research_consensus_cache
            (ts_code, payload_json, source, updated_at)
            VALUES (?, ?, ?, ?)
            """,
            (ts_code, json.dumps(payload, ensure_ascii=False, default=str), payload["source"], updated_at),
        )
    return payload
