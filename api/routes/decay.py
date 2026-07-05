"""Decay API (FR-3) - recall probability, decay states."""
import asyncio
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.database import DecayState, Concept, Interaction
from models.schemas import DecayStateResponse, DecayExplanation
from api.database import get_db, SyncSession
from api.auth import get_current_user
from models.database import Student
from decay_engine.service import (
    get_recall_at_now,
    get_hallucination_score,
    compute_decay_from_history,
)
from api.redis_client import decay_cache_key, cache_get, cache_set

router = APIRouter()


def _compute_decay_sync(student_id: int, concept_id: int):
    """Sync decay computation for thread pool."""
    from decay_engine.service import get_or_create_decay_state

    with SyncSession() as sync_db:
        result = sync_db.execute(
            select(Interaction)
            .where(
                Interaction.student_id == student_id,
                Interaction.concept_id == concept_id,
            )
            .order_by(Interaction.timestamp)
        )
        interactions = list(result.scalars().all())
        if interactions:
            compute_decay_from_history(sync_db, student_id, concept_id, interactions)
        state = get_or_create_decay_state(sync_db, student_id, concept_id)
        sync_db.commit()
        P, st, dt = get_recall_at_now(sync_db, student_id, concept_id, state)
        hs = get_hallucination_score(sync_db, student_id, concept_id)
        return P, st, dt, hs


@router.get("/student/{student_id}/concept/{concept_id}", response_model=DecayStateResponse)
async def get_decay_state(
    student_id: int,
    concept_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """
    Get current decay state and recall probability for student-concept.
    Returns explainability payload.
    """
    if student_id != current_user.id and current_user.role not in ("teacher", "admin"):
        raise HTTPException(status_code=403, detail="Access denied")

    cache_key = decay_cache_key(student_id, concept_id)
    cached = await cache_get(cache_key)
    if cached:
        return DecayStateResponse.model_validate(cached)

    result = await db.execute(select(Concept).where(Concept.id == concept_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Concept not found")

    loop = asyncio.get_event_loop()
    P, state, time_since, hs = await loop.run_in_executor(
        None,
        lambda: _compute_decay_sync(student_id, concept_id),
    )

    effective_lambda = state.lambda_param * (1.0 - hs) if hs < 1.0 else state.lambda_param * 0.5
    explanation = DecayExplanation(
        formula="P(t) = exp(-t / (λ * (1 - HS)))",
        lambda_param=state.lambda_param,
        half_life=state.half_life,
        hallucination_score=hs,
        effective_lambda=effective_lambda,
        time_since_last=time_since,
    )

    resp = DecayStateResponse(
        student_id=student_id,
        concept_id=concept_id,
        recall_probability=P,
        lambda_param=state.lambda_param,
        half_life=state.half_life,
        last_updated=state.last_updated,
        explanation=explanation,
    )

    # #region agent log
    _dump = resp.model_dump(mode="json")
    try:
        import json as _json
        from pathlib import Path
        _logpath = Path(__file__).resolve().parent.parent.parent / ".cursor" / "debug.log"
        _logpath.parent.mkdir(parents=True, exist_ok=True)
        _log = open(_logpath, "a")
        _log.write(_json.dumps({"location": "api/routes/decay.py:before_cache_set", "message": "model_dump(mode=json) before cache", "data": {"last_updated_type": type(_dump.get("last_updated")).__name__}, "timestamp": __import__("time").time(), "sessionId": "debug-session", "hypothesisId": "H1", "runId": "post-fix"}) + "\n")
        _log.close()
    except Exception:
        pass
    # #endregion
    await cache_set(cache_key, _dump, ttl_seconds=60)
    return resp
