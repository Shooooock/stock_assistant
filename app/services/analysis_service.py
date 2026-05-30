from __future__ import annotations

from dataclasses import dataclass
from statistics import mean

from app.core.database import get_conn
from app.services.market_service import get_candles, get_technical_points
from app.services.stock_service import get_stock_overview


@dataclass
class MetricView:
    key: str
    name: str
    value: float | None
    unit: str
    status: str
    range_text: str
    verdict: str
    reasoning: list[str]
    caveat: str

    def as_dict(self) -> dict:
        return self.__dict__


def _status(value: float | None, good: float, watch: float, higher_better: bool = True) -> str:
    if value is None:
        return "unknown"
    if higher_better:
        if value >= good:
            return "good"
        if value >= watch:
            return "watch"
        return "risk"
    if value <= good:
        return "good"
    if value <= watch:
        return "watch"
    return "risk"


def _fmt(value: float | None, suffix: str = "") -> str:
    return "--" if value is None else f"{value:.2f}{suffix}"


def latest_financial(ts_code: str) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM financial_indicators
            WHERE ts_code = ?
            ORDER BY end_date DESC
            LIMIT 1
            """,
            (ts_code,),
        ).fetchone()
    return dict(row) if row else {}


def latest_moneyflow(ts_code: str, limit: int = 60) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM moneyflow_daily
            WHERE ts_code = ?
            ORDER BY trade_date DESC
            LIMIT ?
            """,
            (ts_code, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def build_metric_views(ts_code: str) -> list[dict]:
    overview = get_stock_overview(ts_code)
    fina = latest_financial(ts_code)
    pe = overview.get("pe_ttm")
    pb = overview.get("pb")
    roe = overview.get("roe")
    revenue_yoy = overview.get("revenue_yoy")
    netprofit_yoy = overview.get("netprofit_yoy")
    gross = fina.get("grossprofit_margin")
    net_margin = fina.get("netprofit_margin")
    metrics = [
        MetricView(
            "pe_ttm",
            "PE TTM",
            pe,
            "倍",
            _status(pe, 20, 35, higher_better=False),
            "粗略参考：<20 偏便宜/需排除价值陷阱；20-35 中性；>35 偏贵且依赖增长兑现。",
            "PE 不是越低越好，本质是在比较价格和盈利确定性。",
            [
                f"当前 PE TTM 为 {_fmt(pe)} 倍。",
                "如果盈利增速放缓，较高 PE 会更容易被压缩；如果盈利稳定且行业壁垒强，中等 PE 可以接受。",
                f"当前营收同比 {_fmt(revenue_yoy, '%')}、净利润同比 {_fmt(netprofit_yoy, '%')}，所以估值要和增长一起看。",
            ],
            "行业分位和公司历史分位还未接入，当前判断只是启发式。",
        ),
        MetricView(
            "pb",
            "PB",
            pb,
            "倍",
            _status(pb, 3, 8, higher_better=False),
            "粗略参考：<3 对重资产行业较低；3-8 中性偏高；>8 对净资产回报要求很高。",
            "PB 看的是市场愿意为净资产付多少钱。",
            [
                f"当前 PB 为 {_fmt(pb)} 倍。",
                f"ROE 为 {_fmt(roe, '%')}，高 PB 必须由较高且可持续的 ROE 支撑。",
                "轻资产、品牌型公司 PB 往往偏高，不能只用 PB 判定贵或便宜。",
            ],
            "不同商业模式 PB 可比性很差，银行和白酒不能直接横比。",
        ),
        MetricView(
            "roe",
            "ROE",
            roe,
            "%",
            _status(roe, 15, 8, higher_better=True),
            "粗略参考：>15% 强；8%-15% 中等；<8% 偏弱。",
            "ROE 衡量股东资本赚钱效率。",
            [
                f"当前 ROE 为 {_fmt(roe, '%')}。",
                f"净利率 {_fmt(net_margin, '%')}、资产周转率 {_fmt(fina.get('assets_turn'))}，说明 ROE 来自利润率和周转效率的共同结果。",
                "若 ROE 下降，要继续拆解是利润率下滑、周转变慢，还是杠杆变化。",
            ],
            "单季度 ROE 不能年化硬推，最好看多年趋势。",
        ),
        MetricView(
            "revenue_yoy",
            "营收同比",
            revenue_yoy,
            "%",
            _status(revenue_yoy, 10, 0, higher_better=True),
            "粗略参考：>10% 增长较好；0%-10% 放缓但仍增长；<0 收缩。",
            "营收同比看业务规模是不是还在扩张。",
            [
                f"当前营收同比为 {_fmt(revenue_yoy, '%')}。",
                f"净利润同比为 {_fmt(netprofit_yoy, '%')}，如果利润增速低于营收，通常说明费用、毛利率或产品结构有压力。",
            ],
            "高基数公司增速自然会降，不能简单等同于变差。",
        ),
        MetricView(
            "netprofit_yoy",
            "净利润同比",
            netprofit_yoy,
            "%",
            _status(netprofit_yoy, 10, 0, higher_better=True),
            "粗略参考：>10% 较好；0%-10% 放缓；<0 利润收缩。",
            "净利润同比看盈利是否继续增长。",
            [
                f"当前净利润同比为 {_fmt(netprofit_yoy, '%')}。",
                f"营收同比为 {_fmt(revenue_yoy, '%')}，二者差异可提示盈利质量或费用压力。",
            ],
            "利润可能受非经常性损益影响，后续要接扣非净利润。",
        ),
        MetricView(
            "gross_margin",
            "毛利率",
            gross,
            "%",
            _status(gross, 40, 20, higher_better=True),
            "粗略参考：>40% 说明产品利润空间大；20%-40% 中性；<20% 容易受成本挤压。",
            "毛利率看产品或服务本身的利润空间。",
            [
                f"当前毛利率为 {_fmt(gross, '%')}。",
                f"净利率为 {_fmt(net_margin, '%')}，两者差距可观察销售、管理、税费等成本消耗。",
            ],
            "毛利率必须同行业比较。",
        ),
    ]
    return [metric.as_dict() for metric in metrics]


def build_dupont(ts_code: str) -> dict:
    fina = latest_financial(ts_code)
    roe = fina.get("roe")
    net_margin = fina.get("netprofit_margin")
    assets_turn = fina.get("assets_turn")
    equity_multiplier = None
    if roe and net_margin and assets_turn:
        denominator = (net_margin / 100) * assets_turn
        if denominator:
            equity_multiplier = (roe / 100) / denominator
    reasoning = [
        f"杜邦拆解公式：ROE = 净利率 × 总资产周转率 × 权益乘数。",
        f"当前净利率约 {_fmt(net_margin, '%')}，说明每 100 元收入留下多少净利润。",
        f"总资产周转率约 {_fmt(assets_turn)}，说明资产一年创造收入的效率。",
        f"反推权益乘数约 {_fmt(equity_multiplier)}，用于观察是否靠杠杆放大 ROE。",
    ]
    return {
        "net_margin": net_margin,
        "assets_turn": assets_turn,
        "equity_multiplier": equity_multiplier,
        "reasoning": reasoning,
        "verdict": "如果 ROE 主要来自高净利率而不是高杠杆，质量通常更扎实；如果来自高权益乘数，就要更警惕负债风险。",
    }


def build_moneyflow(ts_code: str) -> dict:
    flows = latest_moneyflow(ts_code, 60)
    if not flows:
        return {
            "status": "unknown",
            "verdict": "暂无资金流数据，不能判断主力是否仍在。",
            "reasoning": ["需要先点击刷新同步 Tushare moneyflow，或确认账号有该接口权限。"],
            "stats": {},
        }
    recent5 = flows[:5]
    recent20 = flows[:20]
    sum5 = sum(float(row.get("net_mf_amount") or 0) for row in recent5)
    sum20 = sum(float(row.get("net_mf_amount") or 0) for row in recent20)
    pos20 = sum(1 for row in recent20 if float(row.get("net_mf_amount") or 0) > 0)
    status = "good" if sum20 > 0 and pos20 >= 11 else "watch" if sum20 > 0 or pos20 >= 9 else "risk"
    verdict = {
        "good": "近 20 日资金净流入和正流入天数都偏积极，说明大资金仍有参与迹象。",
        "watch": "资金信号分歧，不能说主力明显撤退，也不能确认持续加仓。",
        "risk": "近 20 日资金净流入偏弱，若同时放量下跌，要警惕资金撤出。",
    }[status]
    return {
        "status": status,
        "verdict": verdict,
        "stats": {
            "main_net_inflow_5d": round(sum5, 2),
            "main_net_inflow_20d": round(sum20, 2),
            "positive_days_20d": pos20,
        },
        "reasoning": [
            f"近 5 日主力净流入合计约 {sum5:.2f} 万元。",
            f"近 20 日主力净流入合计约 {sum20:.2f} 万元，20 日中 {pos20} 天为净流入。",
            "资金流是交易所外部平台按成交单拆分估算出来的行为线索，不是事实真相。",
            "判断“主力还在不在”必须同时看价格是否破位、成交量是否异常放大、基本面是否恶化。",
        ],
    }


def build_technical(ts_code: str) -> dict:
    candles = get_candles(ts_code, "daily", "qfq")
    points = get_technical_points(candles)
    if not candles or not points:
        return {"status": "unknown", "reasoning": ["暂无行情数据。"]}
    latest = candles[-1]
    point = points[-1]
    closes = [c.close for c in candles[-20:]]
    avg_volume = mean([c.volume for c in candles[-20:]]) if len(candles) >= 20 else latest.volume
    trend_status = "good" if point.get("ma20") and latest.close > point["ma20"] else "risk"
    return {
        "status": trend_status,
        "latest_close": latest.close,
        "ma5": point.get("ma5"),
        "ma20": point.get("ma20"),
        "ma60": point.get("ma60"),
        "rsi6": point.get("rsi6"),
        "reasoning": [
            f"最新收盘价 {latest.close:.2f}，MA20 为 {_fmt(point.get('ma20'))}，价格在 MA20 {'上方' if trend_status == 'good' else '下方'}。",
            f"近 20 日收盘区间为 {min(closes):.2f}-{max(closes):.2f}。",
            f"最新成交量 {latest.volume:.2f}，近 20 日均量约 {avg_volume:.2f}。",
            "技术指标解释历史走势和交易情绪，不能单独预测未来。",
        ],
    }


def build_composite(ts_code: str) -> dict:
    metrics = build_metric_views(ts_code)
    dupont = build_dupont(ts_code)
    moneyflow = build_moneyflow(ts_code)
    technical = build_technical(ts_code)
    good = [m for m in metrics if m["status"] == "good"]
    risk = [m for m in metrics if m["status"] == "risk"]
    summary = [
        f"当前更适合看成一个“基本面仍有质量，但增长和估值需要复核”的案例。",
        f"正面证据：{'; '.join(m['name'] for m in good) if good else '暂无明显强项'}。",
        f"需要警惕：{'; '.join(m['name'] for m in risk) if risk else '暂无单项触发明显风险'}。",
        f"资金行为：{moneyflow['verdict']}",
        "这个结论解释的是现有历史数据和最近行为，不预测未来价格。",
    ]
    return {
        "ts_code": ts_code,
        "metrics": metrics,
        "dupont": dupont,
        "moneyflow": moneyflow,
        "technical": technical,
        "summary": summary,
    }
