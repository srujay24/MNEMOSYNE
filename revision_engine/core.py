"""Revision recommendation logic - optimal windows, priority scores."""
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import select

from models.database import Concept, DecayState
from decay_engine.core import half_life_from_lambda


def compute_revision_list(
    session: Session,
    student_id: int,
    recall_map: dict[int, float],
    cascade_risk: set[int],
    limit: int = 10,
) -> list[dict]:
    """
    Compute revision recommendations for a student.

    Prioritize by: low P, cascade risk, "what will vanish next" (short half-life + low P).
    """
    items = []

    result = session.execute(
        select(DecayState, Concept)
        .join(Concept, DecayState.concept_id == Concept.id)
        .where(DecayState.student_id == student_id)
    )

    for state, concept in result:
        P = recall_map.get(concept.id, 0.5)
        HL = state.half_life  # seconds
        at_risk = concept.id in cascade_risk

        # Priority: higher = more urgent
        # Base: inverse of recall (low P = high priority)
        priority = (1.0 - P) * 10
        if at_risk:
            priority += 5
        # Shorter half-life = decays faster = more urgent
        if HL > 0:
            priority += 10.0 / (1.0 + HL / 86400)  # boost for sub-day half-lives

        # Suggested revision: before P drops below 0.5
        # t such that P(t) = 0.5 => t = λ * ln(2) = HL
        suggested = datetime.utcnow() + timedelta(seconds=HL * 0.5)  # revise at half of HL

        urgency = "high" if priority > 10 else "medium" if priority > 5 else "low"
        reason = "Cascade risk" if at_risk else ("Low recall" if P < 0.5 else "Decay prevention")

        items.append({
            "concept_id": concept.id,
            "concept_name": concept.name,
            "priority_score": round(priority, 2),
            "suggested_revision_date": suggested,
            "urgency": urgency,
            "reason": reason,
            "recall_probability": round(P, 4),
        })

    # Sort by priority descending
    items.sort(key=lambda x: x["priority_score"], reverse=True)
    return items[:limit]
