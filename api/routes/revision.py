"""Revision recommendation API (FR-6)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.database import DecayState, Concept
from models.schemas import RevisionItem
from api.database import get_db
from api.auth import get_current_user
from models.database import Student
from api.redis_client import revision_cache_key, cache_get, cache_set, get_redis
from revision_engine.core import compute_revision_list
from graph_engine.neo4j_sync import load_graph_from_neo4j
from graph_engine.core import compute_propagated_recall, find_cascade_risk_concepts
import asyncio
from api.database import SyncSession


def _compute_revision_list_sync(student_id: int) -> list[dict]:
    """Compute revision list using sync session."""
    with SyncSession() as session:
        from decay_engine.service import get_recall_at_now
        recall_map = {}
        result = session.execute(select(DecayState).where(DecayState.student_id == student_id))
        for row in result.scalars().all():
            P, _, _ = get_recall_at_now(session, student_id, row.concept_id, row)
            recall_map[row.concept_id] = P

    import networkx as nx
    try:
        G = __import__("graph_engine.neo4j_sync", fromlist=["load_graph_sync"]).load_graph_sync()
    except Exception:
        G = nx.DiGraph()

    prop = compute_propagated_recall(G, recall_map)
    cascade = find_cascade_risk_concepts(G, prop)

    with SyncSession() as session:
        items = compute_revision_list(session, student_id, prop, cascade, limit=20)

    return items


router = APIRouter()


@router.get("/student/{student_id}/recommendations", response_model=list[RevisionItem])
async def get_revision_recommendations(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """
    Get revision recommendations - "what will vanish next", priority heatmap data.
    Cached in Redis.
    """
    if student_id != current_user.id and current_user.role not in ("teacher", "admin"):
        raise HTTPException(status_code=403, detail="Access denied")

    cache_key = revision_cache_key(student_id)
    cached = await cache_get(cache_key)
    if cached:
        from datetime import datetime
        return [
            RevisionItem(
                **{
                    **it,
                    "suggested_revision_date": datetime.fromisoformat(it["suggested_revision_date"])
                    if isinstance(it.get("suggested_revision_date"), str)
                    else it["suggested_revision_date"],
                }
            )
            for it in cached
        ]

    loop = asyncio.get_event_loop()
    items = await loop.run_in_executor(None, lambda: _compute_revision_list_sync(student_id))

    serialized = [
        {
            **it,
            "suggested_revision_date": it["suggested_revision_date"].isoformat()
            if hasattr(it["suggested_revision_date"], "isoformat")
            else it["suggested_revision_date"],
        }
        for it in items
    ]
    await cache_set(cache_key, serialized, ttl_seconds=300)

    return [RevisionItem(**it) for it in items]
