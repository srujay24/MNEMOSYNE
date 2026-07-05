"""
Demo script: simulate time passing for presentations.
Run different scenarios to show decay/recall without waiting for real time.

Usage:
  python scripts/demo.py setup       # Initial setup (same as seed)
  python scripts/demo.py decayed     # "Forgotten" state: last studied 7-5-3 days ago
  python scripts/demo.py fresh       # "Just studied" state: last studied 2d-1d-2h ago
  python scripts/demo.py age 5       # Simulate 5 days passing (shift all timestamps back)
  python scripts/demo.py age -2      # Simulate going back 2 days (undo aging)
"""
import asyncio
import sys
from datetime import datetime, timedelta
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from api.database import SyncSession
from api.auth import get_password_hash
from models.database import Student, Concept, Interaction, DecayState
from graph_engine.neo4j_sync import sync_concepts_to_neo4j
from decay_engine.service import compute_decay_from_history

DEMO_EMAIL = "student@test.com"
CONCEPT_NAMES = ["Algebra Basics", "Linear Equations", "Quadratic Equations"]


def _ensure_user_and_concepts(session: Session):
    """Ensure demo user and concepts exist."""
    student = session.execute(select(Student).where(Student.email == DEMO_EMAIL)).scalar_one_or_none()
    if not student:
        student = Student(
            email=DEMO_EMAIL,
            hashed_password=get_password_hash("student123"),
            full_name="Demo Student",
            role="student",
        )
        session.add(student)
        session.flush()
        print(f"Created {DEMO_EMAIL} / student123")
    concepts = list(session.execute(select(Concept).where(Concept.name.in_(CONCEPT_NAMES))).scalars().all())
    if len(concepts) < 3:
        for name, subject, desc in [
            ("Algebra Basics", "math", "Variables and expressions"),
            ("Linear Equations", "math", "Solving ax + b = c"),
            ("Quadratic Equations", "math", "Solving ax² + bx + c = 0"),
        ]:
            if not session.execute(select(Concept).where(Concept.name == name)).scalar_one_or_none():
                c = Concept(name=name, subject=subject, description=desc)
                session.add(c)
                session.flush()
        session.commit()
        concepts = list(session.execute(select(Concept).where(Concept.name.in_(CONCEPT_NAMES))).scalars().all())
    return student, concepts


def _delete_interactions_and_decay(session: Session, student_id: int):
    """Remove interactions and decay states for demo user."""
    session.execute(delete(Interaction).where(Interaction.student_id == student_id))
    session.execute(delete(DecayState).where(DecayState.student_id == student_id))
    session.commit()


def _seed_interactions(session: Session, student_id: int, concepts: list, days_ago_list: list):
    """Seed interactions at given days-ago offsets."""
    now = datetime.utcnow()
    for i, concept in enumerate(concepts):
        accuracies = [0.6 + (i * 0.1), 0.75 + (i * 0.05), 0.85 + (i * 0.03)]
        for j, days_ago in enumerate(days_ago_list):
            ts = now - timedelta(days=days_ago)
            interaction = Interaction(
                student_id=student_id,
                concept_id=concept.id,
                timestamp=ts,
                accuracy=min(0.99, accuracies[j]),
                response_time=2.0 + j,
                attempts=1,
            )
            session.add(interaction)
    session.commit()


def _recompute_decay(session: Session, student_id: int, concepts: list):
    """Recompute decay states from interactions."""
    for concept in concepts:
        interactions = list(
            session.execute(
                select(Interaction)
                .where(
                    Interaction.student_id == student_id,
                    Interaction.concept_id == concept.id,
                )
                .order_by(Interaction.timestamp)
            ).scalars().all()
        )
        if interactions:
            compute_decay_from_history(session, student_id, concept.id, interactions)
    session.commit()


def _invalidate_cache(student_id: int):
    """Invalidate Redis caches so dashboard shows fresh data."""
    try:
        from config import settings
        import redis
        r = redis.from_url(settings.redis_url, decode_responses=True)
        r.delete(f"revision:student:{student_id}")
    except Exception:
        pass


def cmd_setup():
    """Initial setup: same as seed for demo user."""
    with SyncSession() as session:
        student, concepts = _ensure_user_and_concepts(session)
        if not concepts:
            print("Concepts not found. Run seed.py first.")
            return
        _delete_interactions_and_decay(session, student.id)
        _seed_interactions(session, student.id, concepts, [5, 3, 1])
        _recompute_decay(session, student.id, concepts)
        _invalidate_cache(student.id)
    print("Demo setup complete. Log in as student@test.com / student123")


def cmd_decayed():
    """Decayed state: last studied 7, 5, 3 days ago. High urgency, low recall."""
    with SyncSession() as session:
        student, concepts = _ensure_user_and_concepts(session)
        if not concepts:
            print("Concepts not found. Run seed.py first.")
            return
        _delete_interactions_and_decay(session, student.id)
        _seed_interactions(session, student.id, concepts, [7, 5, 3])
        _recompute_decay(session, student.id, concepts)
        _invalidate_cache(student.id)
    print("Scenario: DECAYED (last studied 7–3 days ago). Refresh the dashboard.")


def cmd_fresh():
    """Fresh state: last studied 2d, 1d, 2h ago. Low urgency, high recall."""
    with SyncSession() as session:
        student, concepts = _ensure_user_and_concepts(session)
        if not concepts:
            print("Concepts not found. Run seed.py first.")
            return
        _delete_interactions_and_decay(session, student.id)
        # 2 days, 1 day, 2 hours ago
        now = datetime.utcnow()
        for i, concept in enumerate(concepts):
            accuracies = [0.6 + (i * 0.1), 0.75 + (i * 0.05), 0.85 + (i * 0.03)]
            for j, delta in enumerate([timedelta(days=2), timedelta(days=1), timedelta(hours=2)]):
                ts = now - delta
                interaction = Interaction(
                    student_id=student.id,
                    concept_id=concept.id,
                    timestamp=ts,
                    accuracy=min(0.99, accuracies[j]),
                    response_time=2.0 + j,
                    attempts=1,
                )
                session.add(interaction)
        session.commit()
        _recompute_decay(session, student.id, concepts)
        _invalidate_cache(student.id)
    print("Scenario: FRESH (last studied 2d–2h ago). Refresh the dashboard.")


def cmd_age(days: int):
    """Simulate time passing: shift all interaction timestamps back by N days."""
    with SyncSession() as session:
        student = session.execute(select(Student).where(Student.email == DEMO_EMAIL)).scalar_one_or_none()
        if not student:
            print(f"{DEMO_EMAIL} not found. Run 'python scripts/demo.py setup' first.")
            return
        concepts = list(session.execute(select(Concept).where(Concept.name.in_(CONCEPT_NAMES))).scalars().all())
        delta = timedelta(days=days)
        result = session.execute(
            select(Interaction).where(Interaction.student_id == student.id)
        )
        for row in result.scalars().all():
            interaction = row
            interaction.timestamp = interaction.timestamp - delta
        session.commit()
        _recompute_decay(session, student.id, concepts)
        _invalidate_cache(student.id)
    direction = "forward" if days > 0 else "back"
    print(f"Simulated {abs(days)} days {direction}. Refresh the dashboard.")


def main():
    args = sys.argv[1:] or ["setup"]
    cmd = args[0].lower()

    if cmd == "setup":
        cmd_setup()
    elif cmd == "decayed":
        cmd_decayed()
    elif cmd == "fresh":
        cmd_fresh()
    elif cmd == "age" and len(args) >= 2:
        try:
            days = int(args[1])
            cmd_age(days)
        except ValueError:
            print("Usage: python scripts/demo.py age <days>  (e.g. age 5 or age -2)")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
