"""Decay engine service - computes λ, P(t), stores decay states."""
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.database import DecayState, Interaction, HallucinationScore, Concept
from decay_engine.core import (
    recall_probability,
    half_life_from_lambda,
    online_update_lambda,
)

# Default λ when no history (1 day effective half-life as starting point)
DEFAULT_LAMBDA = 86400.0 / 0.693  # ~124680 seconds


def get_or_create_decay_state(
    session: Session,
    student_id: int,
    concept_id: int,
) -> DecayState:
    """Get or create decay state for student-concept pair."""
    result = session.execute(
        select(DecayState).where(
            DecayState.student_id == student_id,
            DecayState.concept_id == concept_id,
        )
    )
    state = result.scalar_one_or_none()
    if state is None:
        state = DecayState(
            student_id=student_id,
            concept_id=concept_id,
            lambda_param=DEFAULT_LAMBDA,
            half_life=half_life_from_lambda(DEFAULT_LAMBDA),
        )
        session.add(state)
        session.flush()
    return state


def get_hallucination_score(
    session: Session,
    student_id: int,
    concept_id: int,
) -> float:
    """Get hallucination score for student-concept, default 0."""
    result = session.execute(
        select(HallucinationScore).where(
            HallucinationScore.student_id == student_id,
            HallucinationScore.concept_id == concept_id,
        )
    )
    row = result.scalar_one_or_none()
    return row.score if row else 0.0


def compute_decay_from_history(
    session: Session,
    student_id: int,
    concept_id: int,
    interactions: list,
) -> DecayState:
    """
    Compute decay state from interaction history using online update.
    Interactions should be ordered by timestamp ascending.
    """
    state = get_or_create_decay_state(session, student_id, concept_id)
    last_t = None

    for i, interaction in enumerate(interactions):
        t = interaction.timestamp
        if isinstance(t, datetime):
            t = t.timestamp()
        elif hasattr(t, "timestamp"):
            t = t.timestamp()

        if last_t is None:
            # First interaction: initialize λ from accuracy (rough heuristic)
            # High accuracy -> longer half-life
            acc = interaction.accuracy
            lambda_param = DEFAULT_LAMBDA * (0.5 + acc)  # 0.5-1.5x default
            state.lambda_param = max(0.1, lambda_param)
            state.half_life = half_life_from_lambda(state.lambda_param)
            state.last_interaction_at = interaction.timestamp
        else:
            dt = t - last_t
            if dt <= 0:
                continue
            hs = get_hallucination_score(session, student_id, concept_id)
            P = recall_probability(dt, state.lambda_param, hs)
            R = interaction.accuracy
            state.lambda_param = online_update_lambda(
                state.lambda_param, P, R
            )
            state.half_life = half_life_from_lambda(state.lambda_param)
            state.last_interaction_at = interaction.timestamp

        last_t = t

    state.last_updated = datetime.utcnow()
    return state


def get_recall_at_now(
    session: Session,
    student_id: int,
    concept_id: int,
    state: Optional[DecayState] = None,
) -> tuple[float, DecayState, float]:
    """
    Get current recall probability for student-concept.
    Returns (recall_probability, decay_state, time_since_last).
    """
    if state is None:
        state = get_or_create_decay_state(session, student_id, concept_id)

    last_at = state.last_interaction_at
    if last_at is None:
        # No interactions yet - use default low recall
        return 0.5, state, 0.0

    now = datetime.utcnow()
    if hasattr(last_at, "timestamp"):
        last_ts = last_at.timestamp()
    else:
        last_ts = last_at
    now_ts = now.timestamp()
    dt = now_ts - last_ts
    if dt < 0:
        dt = 0

    hs = get_hallucination_score(session, student_id, concept_id)
    P = recall_probability(dt, state.lambda_param, hs)
    return P, state, dt
