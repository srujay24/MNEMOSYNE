"""Initial schema

Revision ID: 001
Revises:
Create Date: 2025-01-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=True),
        sa.Column("role", sa.String(50), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_students_email", "students", ["email"], unique=True)

    op.create_table(
        "concepts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("subject", sa.String(100), nullable=True),
        sa.Column("description", sa.String(1000), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_concepts_name", "concepts", ["name"], unique=False)
    op.create_index("ix_concepts_subject", "concepts", ["subject"], unique=False)

    op.create_table(
        "interactions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("concept_id", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.Column("accuracy", sa.Float(), nullable=False),
        sa.Column("response_time", sa.Float(), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=True),
        sa.Column("idempotency_key", sa.String(255), nullable=True),
        sa.ForeignKeyConstraint(["concept_id"], ["concepts.id"]),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_interactions_student_concept_time", "interactions", ["student_id", "concept_id", "timestamp"], unique=False)
    op.create_index("ix_interactions_concept_id", "interactions", ["concept_id"], unique=False)
    op.create_index("ix_interactions_student_id", "interactions", ["student_id"], unique=False)
    op.create_index("ix_interactions_idempotency_key", "interactions", ["idempotency_key"], unique=True)

    op.create_table(
        "decay_states",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("concept_id", sa.Integer(), nullable=False),
        sa.Column("lambda_param", sa.Float(), nullable=False),
        sa.Column("half_life", sa.Float(), nullable=False),
        sa.Column("last_updated", sa.DateTime(), nullable=True),
        sa.Column("last_interaction_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["concept_id"], ["concepts.id"]),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_decay_states_student_concept", "decay_states", ["student_id", "concept_id"], unique=True)
    op.create_index("ix_decay_states_concept_id", "decay_states", ["concept_id"], unique=False)
    op.create_index("ix_decay_states_student_id", "decay_states", ["student_id"], unique=False)

    op.create_table(
        "hallucination_scores",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("concept_id", sa.Integer(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("last_updated", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["concept_id"], ["concepts.id"]),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_hallucination_scores_student_concept", "hallucination_scores", ["student_id", "concept_id"], unique=True)
    op.create_index("ix_hallucination_scores_concept_id", "hallucination_scores", ["concept_id"], unique=False)
    op.create_index("ix_hallucination_scores_student_id", "hallucination_scores", ["student_id"], unique=False)


def downgrade() -> None:
    op.drop_table("hallucination_scores")
    op.drop_table("decay_states")
    op.drop_table("interactions")
    op.drop_table("concepts")
    op.drop_table("students")
