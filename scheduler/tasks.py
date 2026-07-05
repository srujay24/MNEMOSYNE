"""Celery tasks for decay recomputation and revision refresh."""
import json

from sqlalchemy import select
from scheduler.celery_app import celery_app

from api.database import SyncSession
from models.database import Student, Interaction, DecayState
from decay_engine.service import compute_decay_from_history, get_recall_at_now


@celery_app.task
def recompute_decay_states():
    """Periodic task: recompute decay states for active students."""
    with SyncSession() as session:
        result = session.execute(
            select(Student.id).where(Student.is_active == True)
        )
        student_ids = [r[0] for r in result.fetchall()]

    for student_id in student_ids:
        recompute_student_decay.delay(student_id)


@celery_app.task
def recompute_student_decay(student_id: int):
    """Recompute decay states for one student."""
    with SyncSession() as session:
        result = session.execute(
            select(Interaction.concept_id)
            .where(Interaction.student_id == student_id)
            .distinct()
        )
        concept_ids = [r[0] for r in result.fetchall()]

        for concept_id in concept_ids:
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
                compute_decay_from_history(
                    session, student_id, concept_id, interactions
                )
        session.commit()


@celery_app.task
def refresh_revision_cache(student_id: int):
    """Refresh revision recommendations cache for a student."""
    from revision_engine.core import compute_revision_list
    from graph_engine.neo4j_sync import load_graph_sync
    from graph_engine.core import compute_propagated_recall, find_cascade_risk_concepts
    import redis

    from config import settings
    from api.redis_client import revision_cache_key

    with SyncSession() as session:
        recall_map = {}
        result = session.execute(select(DecayState).where(DecayState.student_id == student_id))
        for row in result.scalars().all():
            P, _, _ = get_recall_at_now(session, student_id, row.concept_id, row)
            recall_map[row.concept_id] = P

        try:
            G = load_graph_sync()
        except Exception:
            import networkx as nx
            G = nx.DiGraph()

        prop = compute_propagated_recall(G, recall_map)
        cascade = find_cascade_risk_concepts(G, prop)
        items = compute_revision_list(session, student_id, prop, cascade)

    r = redis.from_url(settings.redis_url, decode_responses=True)
    key = revision_cache_key(student_id)
    serialized = [{**it, "suggested_revision_date": it["suggested_revision_date"].isoformat()} for it in items]
    r.set(key, json.dumps(serialized), ex=300)
    return {"student_id": student_id, "count": len(items)}
