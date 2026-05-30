from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import requests

from app.services.sample_data import now_utc8


def stock_events(ts_code: str) -> dict:
    symbol = ts_code.split(".")[0]
    events = []
    official_events, official_error = cninfo_announcements(ts_code)
    events.extend(official_events)

    try:
        import akshare as ak

        df = ak.stock_news_em(symbol=symbol)
        for row in df.head(20).to_dict(orient="records"):
            events.append(
                {
                    "title": row.get("新闻标题"),
                    "summary": row.get("新闻内容"),
                    "published_at": row.get("发布时间"),
                    "source": row.get("文章来源"),
                    "url": row.get("新闻链接"),
                    "type": classify_event(row.get("新闻标题") or row.get("新闻内容") or ""),
                }
            )
    except Exception as exc:  # noqa: BLE001
        news_error = f"{type(exc).__name__}: {exc}"
    else:
        news_error = ""

    try:
        import akshare as ak

        notices = ak.stock_individual_notice_report(security=symbol)
        for row in notices.head(30).to_dict(orient="records"):
            title = row.get("公告标题")
            events.append(
                {
                    "title": title,
                    "summary": row.get("公告类型"),
                    "published_at": row.get("公告日期"),
                    "source": "东方财富公告",
                    "url": row.get("网址"),
                    "type": classify_event(f"{title} {row.get('公告类型')}"),
                }
            )
    except Exception as exc:  # noqa: BLE001
        notice_error = f"{type(exc).__name__}: {exc}"
    else:
        notice_error = ""

    return {
        "ts_code": ts_code,
        "events": events,
        "source": "cninfo+akshare-eastmoney",
        "updated_at": now_utc8(),
        "message": "; ".join(part for part in (official_error, news_error, notice_error) if part),
    }


def cninfo_announcements(ts_code: str, days: int = 540) -> tuple[list[dict[str, Any]], str]:
    symbol = ts_code.split(".")[0]
    market = "sse" if ts_code.endswith(".SH") else "szse"
    plate = "sse" if ts_code.endswith(".SH") else "sz"
    org_prefix = "gssh0" if ts_code.endswith(".SH") else "gssz0"
    end = datetime.now()
    start = end - timedelta(days=days)
    payload = {
        "stock": f"{symbol},{org_prefix}{symbol}",
        "tabName": "fulltext",
        "pageSize": "30",
        "pageNum": "1",
        "column": market,
        "plate": plate,
        "seDate": f"{start:%Y-%m-%d}~{end:%Y-%m-%d}",
        "isHLtitle": "false",
    }
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Referer": "http://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search",
    }
    try:
        response = requests.post("http://www.cninfo.com.cn/new/hisAnnouncement/query", data=payload, headers=headers, timeout=15)
        response.raise_for_status()
        data = response.json()
        rows = data.get("announcements") or []
        events = []
        for row in rows[:30]:
            title = row.get("announcementTitle") or row.get("shortTitle") or ""
            timestamp = row.get("announcementTime")
            published_at = datetime.fromtimestamp(timestamp / 1000).strftime("%Y-%m-%d") if timestamp else ""
            adjunct = row.get("adjunctUrl") or ""
            events.append(
                {
                    "title": title,
                    "summary": classify_event(title),
                    "published_at": published_at,
                    "source": "巨潮资讯",
                    "url": f"http://static.cninfo.com.cn/{adjunct}" if adjunct else "http://www.cninfo.com.cn/",
                    "type": classify_event(title),
                }
            )
        return events, "" if events else "巨潮公告未返回记录"
    except Exception as exc:  # noqa: BLE001 - keep Eastmoney fallback useful.
        return [], f"巨潮公告：{type(exc).__name__}: {exc}"


def classify_event(text: str) -> str:
    if any(word in text for word in ("回购", "增持", "减持", "股本变动")):
        return "capital_action"
    if any(word in text for word in ("一季报", "半年报", "年报", "业绩", "净利润", "营收")):
        return "earnings"
    if any(word in text for word in ("分红", "派息", "权益分派")):
        return "dividend"
    if any(word in text for word in ("董事", "高管", "监事", "任职", "辞职")):
        return "governance"
    if any(word in text for word in ("诉讼", "处罚", "风险", "监管")):
        return "risk"
    return "news"
