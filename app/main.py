from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import routes_analysis, routes_enrichment, routes_events, routes_market, routes_report, routes_score, routes_settings, routes_stocks
from app.core.config import get_settings
from app.services.sync_service import ensure_initial_data


settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "tauri://localhost",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_stocks.router, prefix=settings.api_prefix)
app.include_router(routes_market.router, prefix=settings.api_prefix)
app.include_router(routes_score.router, prefix=settings.api_prefix)
app.include_router(routes_report.router, prefix=settings.api_prefix)
app.include_router(routes_settings.router, prefix=settings.api_prefix)
app.include_router(routes_analysis.router, prefix=settings.api_prefix)
app.include_router(routes_events.router, prefix=settings.api_prefix)
app.include_router(routes_enrichment.router, prefix=settings.api_prefix)


@app.on_event("startup")
def startup() -> None:
    ensure_initial_data()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": settings.app_name}
