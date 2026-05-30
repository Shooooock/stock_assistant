from __future__ import annotations

from fastapi import APIRouter

from app.services.enrichment_service import (
    financial_quality,
    financial_statements,
    industry_compare,
    research_consensus,
    research_reports,
    valuation_percentiles,
)


router = APIRouter(tags=["enrichment"])


@router.get("/financials/{ts_code}/statements")
def statements(ts_code: str) -> dict:
    return financial_statements(ts_code)


@router.get("/financials/{ts_code}/quality")
def quality(ts_code: str) -> dict:
    return financial_quality(ts_code)


@router.get("/valuation/{ts_code}/percentiles")
def percentiles(ts_code: str) -> dict:
    return valuation_percentiles(ts_code)


@router.get("/industry/{ts_code}/compare")
def industry(ts_code: str) -> dict:
    return industry_compare(ts_code)


@router.get("/research/{ts_code}/reports")
def research(ts_code: str) -> dict:
    return research_reports(ts_code)


@router.get("/research/{ts_code}/consensus")
def consensus(ts_code: str) -> dict:
    return research_consensus(ts_code)
