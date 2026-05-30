from __future__ import annotations

from fastapi import APIRouter

from app.models.schemas import ScoreResponse
from app.services.scoring_service import calculate_score


router = APIRouter(prefix="/score", tags=["score"])


@router.get("/{ts_code}", response_model=ScoreResponse)
def score(ts_code: str) -> dict:
    return calculate_score(ts_code)
