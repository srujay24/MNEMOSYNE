"""Seed script for local development."""
import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select
from api.database import SyncSession
from api.auth import get_password_hash
from models.database import Student, Concept, Interaction
from graph_engine.neo4j_sync import sync_concepts_to_neo4j
from decay_engine.service import compute_decay_from_history


def seed():
    with SyncSession() as session:
        # Create or reset admin/teacher and student (always set known passwords so login works)
        admin = session.execute(select(Student).where(Student.email == "admin@test.com")).scalar_one_or_none()
        if not admin:
            admin = Student(
                email="admin@test.com",
                hashed_password=get_password_hash("admin123"),
                full_name="Admin",
                role="admin",
            )
            session.add(admin)
            session.flush()
            print("Created admin@test.com / admin123")
        else:
            admin.hashed_password = get_password_hash("admin123")
            print("Reset password for admin@test.com / admin123")

        # Create or reset student for testing dashboard (review session, vanish next, expiry, heatmap)
        student = session.execute(select(Student).where(Student.email == "student@test.com")).scalar_one_or_none()
        if not student:
            student = Student(
                email="student@test.com",
                hashed_password=get_password_hash("student123"),
                full_name="Test Student",
                role="student",
            )
            session.add(student)
            session.flush()
            print("Created student@test.com / student123")
        else:
            student.hashed_password = get_password_hash("student123")
            print("Reset password for student@test.com / student123")

        # Create sample concepts
        concepts_data = [
            ("Algebra Basics", "math", "Variables and expressions"),
            ("Linear Equations", "math", "Solving ax + b = c"),
            ("Quadratic Equations", "math", "Solving ax² + bx + c = 0"),
        ]
        created = []
        for name, subject, desc in concepts_data:
            existing = session.execute(select(Concept).where(Concept.name == name)).scalar_one_or_none()
            if not existing:
                c = Concept(name=name, subject=subject, description=desc)
                session.add(c)
                session.flush()
                created.append({"id": c.id, "name": c.name, "subject": c.subject})
        session.commit()

        if created:
            # Sync to Neo4j and add prerequisite edges
            edges = []
            if len(created) >= 2:
                edges.append((created[0]["id"], created[1]["id"], 1.0))
            if len(created) >= 3:
                edges.append((created[1]["id"], created[2]["id"], 1.0))
            asyncio.run(sync_concepts_to_neo4j(created, edges))
            print(f"Created concepts: {[c['name'] for c in created]}")

    # Seed interactions and decay state so review session, "what will vanish next",
    # concept expiry clock, and priority heatmap show data (for both student and admin).
    concept_names = [c[0] for c in concepts_data]
    for email in ("student@test.com", "admin@test.com"):
        with SyncSession() as session:
            user = session.execute(select(Student).where(Student.email == email)).scalar_one_or_none()
            if not user:
                continue
            concepts = list(
                session.execute(select(Concept).where(Concept.name.in_(concept_names))).scalars().all()
            )
            if not concepts:
                continue

            now = datetime.utcnow()
            # Past study sessions: 5d, 3d, 1d ago with varying accuracy so decay/recall differ per concept
            for i, concept in enumerate(concepts):
                existing = session.execute(
                    select(Interaction).where(
                        Interaction.student_id == user.id,
                        Interaction.concept_id == concept.id,
                    )
                ).scalar_one_or_none()
                if existing:
                    continue
                # 3 interactions per concept so decay state has history (accuracy 0.6–0.95)
                accuracies = [0.6 + (i * 0.1), 0.75 + (i * 0.05), 0.85 + (i * 0.03)]
                for j, days_ago in enumerate([5, 3, 1]):
                    ts = now - timedelta(days=days_ago)
                    interaction = Interaction(
                        student_id=user.id,
                        concept_id=concept.id,
                        timestamp=ts,
                        accuracy=min(0.99, accuracies[j]),
                        response_time=2.0 + j,
                        attempts=1,
                    )
                    session.add(interaction)
            session.commit()

            # Recompute decay states from interaction history (so DecayState rows exist for recommendations/expiry)
            for concept in concepts:
                interactions_result = session.execute(
                    select(Interaction)
                    .where(
                        Interaction.student_id == user.id,
                        Interaction.concept_id == concept.id,
                    )
                    .order_by(Interaction.timestamp)
                )
                interactions = list(interactions_result.scalars().all())
                if interactions:
                    compute_decay_from_history(session, user.id, concept.id, interactions)
            session.commit()
            print(f"Seeded interactions and decay state for {email} (review session, vanish next, expiry, heatmap will show data)")
