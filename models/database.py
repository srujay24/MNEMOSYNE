"""SQLAlchemy database models for Mnemosyne."""
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Index,
    Boolean,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Student(Base):
    """Student entity."""

    __tablename__ = "students"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(String(50), default="student")  # student, teacher, admin
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Concept(Base):
    """Concept entity."""

    __tablename__ = "concepts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, index=True)
    subject = Column(String(100), nullable=True, index=True)  # for multi-subject (Phase 2)
    description = Column(String(1000), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Interaction(Base):
    """Student-concept interaction log."""

    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    concept_id = Column(Integer, ForeignKey("concepts.id"), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)
    accuracy = Column(Float, nullable=False)  # 0..1 observed recall
    response_time = Column(Float, nullable=True)  # seconds
    attempts = Column(Integer, default=1)  # number of attempts before correct
    idempotency_key = Column(String(255), unique=True, nullable=True, index=True)

    __table_args__ = (
        Index("ix_interactions_student_concept_time", "student_id", "concept_id", "timestamp"),
    )


class DecayState(Base):
    """Per student-concept decay state (λ, half-life)."""

    __tablename__ = "decay_states"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    concept_id = Column(Integer, ForeignKey("concepts.id"), nullable=False, index=True)
    lambda_param = Column(Float, nullable=False)  # decay timescale
    half_life = Column(Float, nullable=False)  # HL = λ * ln(2)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_interaction_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_decay_states_student_concept", "student_id", "concept_id", unique=True),
    )


class HallucinationScore(Base):
    """Per student-concept hallucination score."""

    __tablename__ = "hallucination_scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    concept_id = Column(Integer, ForeignKey("concepts.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)  # 0..1, higher = more hallucination
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index("ix_hallucination_scores_student_concept", "student_id", "concept_id", unique=True),
    )
