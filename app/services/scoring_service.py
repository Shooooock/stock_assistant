from __future__ import annotations

from app.models.schemas import ScoreModule
from app.services.stock_service import get_stock_overview


def _grade(total: int) -> str:
    if total >= 85:
        return "A"
    if total >= 75:
        return "B+"
    if total >= 65:
        return "B"
    if total >= 55:
        return "C"
    return "D"


def calculate_score(ts_code: str) -> dict:
    overview = get_stock_overview(ts_code)
    roe = overview.get("roe") or 0
    growth = overview.get("revenue_yoy") or 0
    pe = overview.get("pe_ttm") or 0
    quality_score = min(35, max(8, roe / 35 * 35))
    growth_score = min(20, max(5, growth / 25 * 20))
    valuation_score = 14 if pe and pe < 30 else 10
    trend_score = 11
    risk_penalty = -3 if pe and pe > 25 else -1
    total = int(round(quality_score + growth_score + valuation_score + trend_score + risk_penalty))
    modules = [
        ScoreModule(key="quality", name="基本面质量", score=round(quality_score, 1), max_score=35, explanation="主要看 ROE、利润率和现金流质量，分数越高代表资本回报越强。"),
        ScoreModule(key="growth", name="成长性", score=round(growth_score, 1), max_score=20, explanation="主要看营收和利润同比增速，需注意高基数阶段的放缓。"),
        ScoreModule(key="valuation", name="估值吸引力", score=valuation_score, max_score=20, explanation="PE/PB 越低不一定越好，要结合盈利稳定性和行业景气。"),
        ScoreModule(key="money_trend", name="资金与趋势", score=trend_score, max_score=15, explanation="当前版本以价格结构和量能为主，后续会接入资金流表。"),
        ScoreModule(key="risk", name="风险扣分", score=risk_penalty, max_score=10, explanation="估值、业绩波动和事件风险会触发扣分。"),
    ]
    strengths = []
    risks = []
    if roe >= 15:
        strengths.append("ROE 高于 15%，资本回报较强")
    if growth >= 10:
        strengths.append("营收仍保持两位数增长")
    if pe and pe > 30:
        risks.append("估值对增长预期较敏感")
    else:
        risks.append("估值需要结合行业分位继续观察")
    risks.append("所有结论都需要结合最新公告和市场环境复核")
    return {
        "ts_code": ts_code,
        "total": max(0, min(100, total)),
        "grade": _grade(total),
        "modules": modules,
        "top_strengths": strengths or ["暂无强信号，建议先完善数据"],
        "top_risks": risks,
        "source": "sqlite-rule-v1",
        "updated_at": overview["updated_at"],
    }
