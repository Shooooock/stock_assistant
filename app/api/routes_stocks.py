from __future__ import annotations

from fastapi import APIRouter

from app.models.schemas import StockOverview, StockSearchItem, WatchlistRequest
from app.services.stock_service import add_watchlist, get_stock_overview, get_watchlist, remove_watchlist, search_stocks


router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/search", response_model=list[StockSearchItem])
def search(q: str = "") -> list[dict]:
    return search_stocks(q)


@router.get("/watchlist", response_model=list[StockSearchItem])
def watchlist() -> list[dict]:
    return get_watchlist()


@router.post("/watchlist")
def add_to_watchlist(payload: WatchlistRequest) -> dict:
    add_watchlist(payload.ts_code)
    return {"ok": True}


@router.delete("/watchlist/{ts_code}")
def delete_from_watchlist(ts_code: str) -> dict:
    remove_watchlist(ts_code)
    return {"ok": True}


@router.get("/{ts_code}/overview", response_model=StockOverview)
def overview(ts_code: str) -> dict:
    return get_stock_overview(ts_code)
