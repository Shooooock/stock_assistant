from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings
from app.models.schemas import SyncResponse
from app.services.sample_data import now_utc8
from app.services.sync_service import sync_tushare_stock


router = APIRouter(tags=["settings"])


@router.get("/settings")
def settings() -> dict:
    cfg = get_settings()
    return {
        "tushare_configured": bool(cfg.tushare_token),
        "doubao_configured": bool(cfg.doubao_api_key and cfg.doubao_base_url and cfg.doubao_model),
        "database": "data/daily_stock.sqlite",
        "source": "env",
        "updated_at": now_utc8(),
    }


@router.get("/source-health")
def source_health() -> dict:
    cfg = get_settings()
    return {
        "sources": [
            {"name": "Tushare", "configured": bool(cfg.tushare_token), "status": "configured" if cfg.tushare_token else "missing-token"},
            {"name": "AKShare", "configured": True, "status": "available"},
            {"name": "Baostock", "configured": True, "status": "available"},
            {"name": "Doubao", "configured": bool(cfg.doubao_api_key), "status": "configured" if cfg.doubao_api_key else "missing-key"},
        ],
        "source": "local-config",
        "updated_at": now_utc8(),
    }


@router.post("/sync/{ts_code}", response_model=SyncResponse)
def sync_stock(ts_code: str) -> dict:
    try:
        result = sync_tushare_stock(ts_code)
        return {
            "ts_code": ts_code,
            "status": "ok",
            "result": result,
            "message": "同步完成",
            "source": "tushare",
            "updated_at": now_utc8(),
        }
    except Exception as exc:  # noqa: BLE001 - return a visible UI error.
        return {
            "ts_code": ts_code,
            "status": "failed",
            "result": None,
            "message": f"{type(exc).__name__}: {exc}",
            "source": "tushare",
            "updated_at": now_utc8(),
        }
