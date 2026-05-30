from __future__ import annotations

import json

import httpx

from app.core.config import get_settings
from app.services.analysis_service import build_composite
from app.services.enrichment_service import research_consensus, valuation_percentiles
from app.services.stock_service import get_stock_overview


PERSPECTIVES = {
    "learner": "新手学习",
    "buffett": "巴菲特式长期质量",
    "broker": "券商研究员",
    "trader": "交易者",
}


def build_structured_report(ts_code: str) -> dict:
    overview = get_stock_overview(ts_code)
    analysis = build_composite(ts_code)
    return {
        "stock": {
            "ts_code": overview["ts_code"],
            "name": overview["name"],
            "industry": overview.get("industry"),
        },
        "snapshot": {
            "price": overview["latest_price"],
            "market_cap": overview["market_cap"],
            "pe_ttm": overview["pe_ttm"],
            "pb": overview["pb"],
        },
        "analysis": analysis,
        "valuation_percentiles": _optional(valuation_percentiles, ts_code),
        "research_consensus": _optional(research_consensus, ts_code),
        "disclaimer": "仅用于学习和辅助分析，不构成买卖建议。",
        "source": "sqlite",
        "updated_at": overview["updated_at"],
    }


def _optional(fn, *args) -> dict:
    try:
        return fn(*args)
    except Exception as exc:  # noqa: BLE001 - report should survive enrichment outages.
        return {"message": f"{type(exc).__name__}: {exc}"}


def fallback_analysis(report: dict, reason: str | None = None, perspective: str = "learner") -> str:
    stock = report["stock"]
    summary = report["analysis"]["summary"]
    perspective_name = PERSPECTIVES.get(perspective, PERSPECTIVES["learner"])
    focus = {
        "learner": [
            "先把结论拆成证据链：盈利质量、增长、估值、资金行为、技术位置。",
            "看到一个指标时先问：它和谁比？和自己历史比，还是和同行比？",
        ],
        "buffett": [
            "长期质量视角更看重护城河、ROE 来源、现金流含金量和是否依赖高杠杆。",
            "估值不是独立问题，要和长期可持续盈利能力一起看。",
        ],
        "broker": [
            "券商研究员视角会把收入、利润、估值分位、同行比较和一致预期放在一张证据表里。",
            "需要重点复核一致预期的机构数量、EPS 区间、评级分布和是否存在下修风险。",
        ],
        "trader": [
            "交易者视角更关心价格相对均线、量能、资金流和事件催化是否一致。",
            "资金流只能解释近期交易行为，不能当作主力真实意图的证据。",
        ],
    }.get(perspective, [])
    lines = [
        f"{stock['name']}（{stock['ts_code']}）{perspective_name}视角：",
        *[f"- {item}" for item in summary],
        "",
        "这个视角的推理重点：",
        *[f"- {item}" for item in focus],
        "",
        "学习重点：先看盈利质量和增长是否匹配，再看估值是否透支这些增长，最后用资金和技术指标观察市场行为。",
        "风险提示：以上内容解释历史数据和最近行为，不预测未来价格，也不构成买卖建议。",
    ]
    if reason:
        lines.append(f"AI 接口诊断：{reason}")
    return "\n".join(lines)


def _safe_error(response: httpx.Response) -> str:
    text = response.text[:500]
    try:
        payload = response.json()
        text = json.dumps(payload, ensure_ascii=False)[:500]
    except Exception:
        pass
    return f"HTTP {response.status_code}: {text}"


def _extract_responses_text(data: dict) -> str:
    chunks: list[str] = []
    for item in data.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text" and content.get("text"):
                chunks.append(content["text"])
    if chunks:
        return "\n".join(chunks).strip()
    if data.get("output_text"):
        return str(data["output_text"]).strip()
    raise ValueError("responses 接口未返回 output_text")


def _extract_chat_text(data: dict) -> str:
    return data["choices"][0]["message"]["content"].strip()


def _compact_report(report: dict) -> dict:
    analysis = report.get("analysis", {})
    return {
        "stock": report.get("stock"),
        "snapshot": report.get("snapshot"),
        "metrics": [
            {
                "name": item.get("name"),
                "value": item.get("value"),
                "unit": item.get("unit"),
                "status": item.get("status"),
                "verdict": item.get("verdict"),
                "reasoning": item.get("reasoning"),
            }
            for item in analysis.get("metrics", [])
        ],
        "dupont": analysis.get("dupont"),
        "moneyflow": analysis.get("moneyflow"),
        "technical": analysis.get("technical"),
        "summary": analysis.get("summary"),
        "valuation_percentiles": report.get("valuation_percentiles"),
        "research_consensus": report.get("research_consensus"),
        "disclaimer": report.get("disclaimer"),
    }


def llm_analysis(ts_code: str, perspective: str = "learner") -> dict:
    if perspective not in PERSPECTIVES:
        perspective = "learner"
    report = build_structured_report(ts_code)
    settings = get_settings()
    if not (settings.doubao_api_key and settings.doubao_base_url and settings.doubao_model):
        return {"analysis": fallback_analysis(report, "豆包环境变量未配置完整", perspective), "source": "local-rule", "report": report, "perspective": perspective}

    prompt = (
        f"你是一个本地股票学习助手，现在使用“{PERSPECTIVES[perspective]}”视角。只能依据用户给出的结构化事实做解释，不要编造数据。"
        "不要给出保证收益、目标价或明确买卖建议。重点输出推理过程："
        "1. 关键指标怎么看；2. 哪些证据支持；3. 哪些证据反驳；"
        "4. 杜邦拆解说明；5. 资金行为和技术信号只能解释历史；"
        "6. 下一步应该观察什么。"
        "若是巴菲特视角，强调长期质量和现金流；若是券商视角，强调一致预期、估值和同业；"
        "若是交易者视角，强调价格、量能、资金和事件；若是新手视角，强调学习路径。请用中文，条理清晰。"
    )
    compact_report = _compact_report(report)
    report_text = json.dumps(compact_report, ensure_ascii=False, default=str)[:6000]
    try:
        timeout = httpx.Timeout(55.0, connect=8.0)
        with httpx.Client(timeout=timeout) as client:
            response = client.post(
                f"{settings.doubao_base_url.rstrip('/')}/responses",
                headers={"Authorization": f"Bearer {settings.doubao_api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.doubao_model,
                    "input": [
                        {"role": "system", "content": [{"type": "input_text", "text": prompt}]},
                        {"role": "user", "content": [{"type": "input_text", "text": report_text}]},
                    ],
                    "temperature": 0.2,
                    "max_output_tokens": 1600,
                },
            )
            if response.status_code >= 400:
                chat_response = client.post(
                    f"{settings.doubao_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.doubao_api_key}", "Content-Type": "application/json"},
                    json={
                        "model": settings.doubao_model,
                        "messages": [
                            {"role": "system", "content": prompt},
                            {"role": "user", "content": report_text},
                        ],
                        "temperature": 0.2,
                        "max_tokens": 1600,
                    },
                )
                if chat_response.status_code >= 400:
                    reason = f"responses={_safe_error(response)}; chat={_safe_error(chat_response)}"
                    return {"analysis": fallback_analysis(report, reason, perspective), "source": f"local-fallback:{reason}", "report": report, "perspective": perspective}
                return {"analysis": _extract_chat_text(chat_response.json()), "source": "doubao-chat", "report": report, "perspective": perspective}
            try:
                content = _extract_responses_text(response.json())
                return {"analysis": content, "source": "doubao-responses", "report": report, "perspective": perspective}
            except Exception:
                chat_response = client.post(
                    f"{settings.doubao_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {settings.doubao_api_key}", "Content-Type": "application/json"},
                    json={
                        "model": settings.doubao_model,
                        "messages": [
                            {"role": "system", "content": prompt},
                            {"role": "user", "content": report_text},
                        ],
                        "temperature": 0.2,
                        "max_tokens": 1600,
                    },
                )
                if chat_response.status_code >= 400:
                    reason = f"responses_parse_failed; chat={_safe_error(chat_response)}"
                    return {"analysis": fallback_analysis(report, reason, perspective), "source": f"local-fallback:{reason}", "report": report, "perspective": perspective}
                return {"analysis": _extract_chat_text(chat_response.json()), "source": "doubao-chat", "report": report, "perspective": perspective}
    except Exception as exc:  # noqa: BLE001 - local fallback keeps UI useful.
        reason = f"{type(exc).__name__}: {exc}"
        return {"analysis": fallback_analysis(report, reason, perspective), "source": f"local-fallback:{type(exc).__name__}", "report": report, "perspective": perspective}
