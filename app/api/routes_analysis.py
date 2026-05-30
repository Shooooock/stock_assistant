from __future__ import annotations

from fastapi import APIRouter

from app.services.analysis_service import build_composite


router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.get("/{ts_code}")
def analysis(ts_code: str) -> dict:
    return build_composite(ts_code)


@router.get("/{ts_code}/metrics")
def metrics(ts_code: str) -> dict:
    data = build_composite(ts_code)
    return {"ts_code": ts_code, "metrics": data["metrics"]}
