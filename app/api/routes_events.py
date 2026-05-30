from __future__ import annotations

from fastapi import APIRouter

from app.services.event_service import stock_events


router = APIRouter(prefix="/events", tags=["events"])


@router.get("/{ts_code}")
def events(ts_code: str) -> dict:
    return stock_events(ts_code)
