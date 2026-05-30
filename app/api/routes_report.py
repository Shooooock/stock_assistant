from __future__ import annotations

from fastapi import APIRouter, Query

from app.services.report_service import build_structured_report, llm_analysis


router = APIRouter(prefix="/report", tags=["report"])


@router.get("/{ts_code}/structured")
def structured_report(ts_code: str) -> dict:
    return build_structured_report(ts_code)


@router.post("/{ts_code}/llm-analysis")
def analysis(ts_code: str, perspective: str = Query("learner")) -> dict:
    return llm_analysis(ts_code, perspective)
