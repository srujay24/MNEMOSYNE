"""Graph API (FR-5) - concept expiry timeline, dependency collapse map."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.database import Concept, DecayState
from models.schemas import ConceptExpiryItem, DependencyCollapseItem
from api.database import get_db
from api.auth import get_current_user
from models.database import Student
from graph_engine.neo4j_sync import load_graph_from_neo4j
from graph_engine.core import compute_propagated_recall, find_cascade_risk_concepts
from decay_engine.service import get_recall_at_now, get_hallucination_score
from decay_engine.core import recall_probability
from api.database import SyncSession

router = APIRouter()

THRESHOLD = 0.5


def _get_recall_map_sync(student_id: int) -> dict[int, float]:
    """Get recall map for student from decay states."""
    with SyncSession() as session:
        result = session.execute(
            select(DecayState).where(DecayState.student_id == student_id)
        )
        recall_map = {}
        for state in result.scalars().all():
            P, _, _ = get_recall_at_now(session, student_id, state.concept_id, state)
            recall_map[state.concept_id] = P
        return recall_map


@router.get("/student/{student_id}/expiry-timeline", response_model=list[ConceptExpiryItem])
async def get_expiry_timeline(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Get concept expiry timeline - concepts with recall and time to threshold."""
    if student_id != current_user.id and current_user.role not in ("teacher", "admin"):
        raise HTTPException(status_code=403, detail="Access denied")

    import asyncio
    loop = asyncio.get_event_loop()
    recall_map = await loop.run_in_executor(None, lambda: _get_recall_map_sync(student_id))

    G = await load_graph_from_neo4j()
    propagated = compute_propagated_recall(G, recall_map)
    cascade_risk = find_cascade_risk_concepts(G, propagated, THRESHOLD)

    result = await db.execute(
        select(Concept, DecayState)
        .join(DecayState, DecayState.concept_id == Concept.id)
        .where(DecayState.student_id == student_id)
    )
    rows = result.all()
    # #region agent log
    try:
        import json as _json
        from pathlib import Path
        _logpath = Path(__file__).resolve().parent.parent.parent / ".cursor" / "debug.log"
        _logpath.parent.mkdir(parents=True, exist_ok=True)
        _log = open(_logpath, "a")
        _log.write(_json.dumps({"location": "api/routes/graph.py:expiry_timeline", "message": "result iteration", "data": {"result_type": type(result).__name__, "rows_len": len(rows)}, "timestamp": __import__("time").time(), "sessionId": "debug-session", "hypothesisId": "H2"}) + "\n")
        _log.close()
    except Exception as _e:
        try:
            from pathlib import Path as _P
            _logpath = _P(__file__).resolve().parent.parent.parent / ".cursor" / "debug.log"
            _logpath.parent.mkdir(parents=True, exist_ok=True)
            _log = open(_logpath, "a")
            _log.write(_json.dumps({"location": "api/routes/graph.py:expiry_timeline", "message": "result iteration error", "data": {"error": str(_e)}, "timestamp": __import__("time").time(), "sessionId": "debug-session", "hypothesisId": "H2"}) + "\n")
            _log.close()
        except Exception:
            pass
    # #endregion
    items = []
    for concept, state in rows:
        P = propagated.get(concept.id, recall_map.get(concept.id, 0.5))
        # Time to threshold: t such that P(t) = 0.5 => t = λ * ln(2) * ln(2) for current P...
        # Actually: P(t) = P0 * exp(-t/λ) = 0.5 => t = λ * ln(2 * P0)
        if P > THRESHOLD and state.lambda_param > 0:
            import math
            time_to = state.lambda_param * math.log(2 * P) if 2 * P > 0 else None
        else:
            time_to = None

        items.append(ConceptExpiryItem(
            concept_id=concept.id,
            concept_name=concept.name,
            recall_probability=round(P, 4),
            half_life=state.half_life,
            time_to_threshold=time_to,
            cascade_risk=concept.id in cascade_risk,
        ))
    items.sort(key=lambda x: x.recall_probability)
    return items


@router.get("/student/{student_id}/dependency-collapse", response_model=list[DependencyCollapseItem])
async def get_dependency_collapse(
    student_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Get dependency collapse map - which parent concepts put children at risk."""
    if student_id != current_user.id and current_user.role not in ("teacher", "admin"):
        raise HTTPException(status_code=403, detail="Access denied")

    import asyncio
    loop = asyncio.get_event_loop()
    recall_map = await loop.run_in_executor(None, lambda: _get_recall_map_sync(student_id))

    G = await load_graph_from_neo4j()
    propagated = compute_propagated_recall(G, recall_map)

    concept_map = {}
    result = await db.execute(select(Concept))
    for c in result.scalars().all():
        concept_map[c.id] = c.name

    items = []
    for child in G.nodes():
        for parent in G.predecessors(child):
            p_recall = propagated.get(parent, 0.5)
            c_recall = propagated.get(child, 0.5)
            at_risk = p_recall < THRESHOLD
            items.append(DependencyCollapseItem(
                concept_id=child,
                concept_name=concept_map.get(child, f"Concept {child}"),
                parent_concept_id=parent,
                parent_concept_name=concept_map.get(parent, f"Concept {parent}"),
                parent_recall=round(p_recall, 4),
                propagated_recall=round(c_recall, 4),
                at_risk=at_risk,
            ))
    return items
