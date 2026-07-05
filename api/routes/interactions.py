"""Interaction logging API (FR-2)."""
import asyncio
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.database import Interaction, Student, Concept, HallucinationScore
from models.schemas import InteractionCreate, InteractionResponse
from api.database import get_db
from api.auth import get_current_user
from api.redis_client import revision_cache_key, decay_cache_key, cache_delete
from hallucination_engine.core import compute_hallucination_score

router = APIRouter()


def _recompute_decay_for_concept(student_id: int, concept_id: int) -> None:
    """Recompute decay state for one student-concept so dashboard updates immediately."""
    from api.database import SyncSession
    from decay_engine.service import compute_decay_from_history

    with SyncSession() as session:
        interactions_result = session.execute(
            select(Interaction)
            .where(
                Interaction.student_id == student_id,
                Interaction.concept_id == concept_id,
            )
            .order_by(Interaction.timestamp)
        )
        interactions = list(interactions_result.scalars().all())
        if interactions:
            compute_decay_from_history(session, student_id, concept_id, interactions)
            session.commit()


@router.post("", response_model=InteractionResponse)
async def create_interaction(
    body: InteractionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """
    Log a student-concept interaction.
    Optional idempotency_key to avoid duplicates.
    Updates decay state immediately so dashboard and recommendations refresh.
    """
    # Validate student and concept
    if body.student_id != current_user.id and current_user.role not in ("teacher", "admin"):
        raise HTTPException(status_code=403, detail="Cannot log interactions for other students")

    result = await db.execute(select(Concept).where(Concept.id == body.concept_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Concept not found")

    if body.idempotency_key:
        existing = await db.execute(
            select(Interaction).where(Interaction.idempotency_key == body.idempotency_key)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Duplicate idempotency key")

    ts = body.timestamp or datetime.utcnow()
    interaction = Interaction(
        student_id=body.student_id,
        concept_id=body.concept_id,
        timestamp=ts,
        accuracy=body.accuracy,
        response_time=body.response_time,
        attempts=body.attempts,
        idempotency_key=body.idempotency_key,
    )
    db.add(interaction)
    await db.flush()

    # Update hallucination score
    hs = compute_hallucination_score(body.accuracy, body.response_time, body.attempts)
    hs_result = await db.execute(
        select(HallucinationScore).where(
            HallucinationScore.student_id == body.student_id,
            HallucinationScore.concept_id == body.concept_id,
        )
    )
    hs_row = hs_result.scalar_one_or_none()
    if hs_row:
        hs_row.score = (hs_row.score + hs) / 2  # running average
        hs_row.last_updated = datetime.utcnow()
    else:
        hs_row = HallucinationScore(
            student_id=body.student_id,
            concept_id=body.concept_id,
            score=hs,
        )
        db.add(hs_row)

    await db.commit()
    await db.refresh(interaction)

    # Recompute decay state immediately so recommendations/expiry update (no Celery needed)
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(
        None, lambda: _recompute_decay_for_concept(body.student_id, body.concept_id)
    )

    # Invalidate caches so next loadData() fetches fresh recommendations and decay
    try:
        await cache_delete(revision_cache_key(body.student_id))
        await cache_delete(decay_cache_key(body.student_id, body.concept_id))
    except Exception:
        pass  # Redis unavailable; cache will expire, DecayState is still updated

    return interaction
