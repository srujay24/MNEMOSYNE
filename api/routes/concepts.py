"""Concept CRUD and prerequisite graph API (FR-1)."""
import networkx as nx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from models.database import Concept
from models.schemas import (
    ConceptCreate,
    ConceptUpdate,
    ConceptResponse,
    PrerequisiteEdgeCreate,
    PrerequisiteBulkCreate,
    PrerequisiteItem,
)
from api.database import get_db
from api.auth import get_current_user
from models.database import Student
from graph_engine.core import build_graph_from_edges, validate_no_cycles
from graph_engine.neo4j_sync import sync_concepts_to_neo4j, load_graph_from_neo4j, delete_prerequisite_edge

router = APIRouter()


@router.get("", response_model=list[ConceptResponse])
async def list_concepts(
    subject: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """List concepts, optionally filtered by subject."""
    q = select(Concept)
    if subject:
        q = q.where(Concept.subject == subject)
    result = await db.execute(q.order_by(Concept.name))
    return list(result.scalars().all())


@router.post("", response_model=ConceptResponse)
async def create_concept(
    concept: ConceptCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Create a concept."""
    c = Concept(
        name=concept.name,
        subject=concept.subject,
        description=concept.description,
    )
    db.add(c)
    await db.flush()
    await db.refresh(c)
    return c


@router.get("/{concept_id}", response_model=ConceptResponse)
async def get_concept(
    concept_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Get a concept by ID."""
    result = await db.execute(select(Concept).where(Concept.id == concept_id))
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Concept not found")
    return c


@router.patch("/{concept_id}", response_model=ConceptResponse)
async def update_concept(
    concept_id: int,
    update: ConceptUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Update a concept."""
    result = await db.execute(select(Concept).where(Concept.id == concept_id))
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Concept not found")
    if update.name is not None:
        c.name = update.name
    if update.subject is not None:
        c.subject = update.subject
    if update.description is not None:
        c.description = update.description
    await db.flush()
    await db.refresh(c)
    return c


@router.delete("/{concept_id}")
async def delete_concept(
    concept_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Delete a concept."""
    result = await db.execute(select(Concept).where(Concept.id == concept_id))
    c = result.scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail="Concept not found")
    await db.delete(c)
    return {"ok": True}


@router.get("/{concept_id}/prerequisites", response_model=list[PrerequisiteItem])
async def list_prerequisites(
    concept_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """List prerequisite (parent) concepts for a concept."""
    result = await db.execute(select(Concept).where(Concept.id == concept_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Concept not found")
    G = await load_graph_from_neo4j()
    parent_ids = list(G.predecessors(concept_id))
    if not parent_ids:
        return []
    rows = await db.execute(select(Concept.id, Concept.name).where(Concept.id.in_(parent_ids)))
    id_to_name = {r[0]: r[1] for r in rows.all()}
    return [
        PrerequisiteItem(concept_id=pid, concept_name=id_to_name.get(pid, f"Concept {pid}"))
        for pid in parent_ids
    ]


@router.post("/relations")
async def create_relation(
    body: PrerequisiteEdgeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Create a single prerequisite relation (source -> target)."""
    edge = (body.source_concept_id, body.target_concept_id, body.weight)
    for cid in (body.source_concept_id, body.target_concept_id):
        r = await db.execute(select(Concept).where(Concept.id == cid))
        if not r.scalar_one_or_none():
            raise HTTPException(status_code=404, detail=f"Concept not found: {cid}")
    G = await load_graph_from_neo4j()
    G.add_edge(edge[0], edge[1], weight=edge[2])
    try:
        nx.find_cycle(G)
        raise HTTPException(status_code=400, detail="Cycle detected in prerequisite graph")
    except nx.NetworkXNoCycle:
        pass
    concepts_result = await db.execute(
        select(Concept).where(Concept.id.in_([body.source_concept_id, body.target_concept_id]))
    )
    concepts = [
        {"id": c.id, "name": c.name, "subject": c.subject or ""}
        for c in concepts_result.scalars().all()
    ]
    await sync_concepts_to_neo4j(concepts, [edge])
    return {"ok": True}


@router.delete("/relations")
async def remove_relation(
    source_concept_id: int,
    target_concept_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """Remove a single prerequisite relation."""
    await delete_prerequisite_edge(source_concept_id, target_concept_id)
    return {"ok": True}


@router.post("/prerequisites/bulk")
async def bulk_upsert_prerequisites(
    body: PrerequisiteBulkCreate,
    db: AsyncSession = Depends(get_db),
    current_user: Student = Depends(get_current_user),
):
    """
    Bulk upsert prerequisite edges. Validates no cycles.
    """
    edges = [(e.source_concept_id, e.target_concept_id, e.weight) for e in body.edges]

    # Validate concepts exist
    all_ids = set()
    for s, t, _ in edges:
        all_ids.add(s)
        all_ids.add(t)
    result = await db.execute(select(Concept.id).where(Concept.id.in_(all_ids)))
    found = set(r[0] for r in result.fetchall())
    missing = all_ids - found
    if missing:
        raise HTTPException(status_code=400, detail=f"Concepts not found: {missing}")

    # Validate no cycles
    if not validate_no_cycles(edges):
        raise HTTPException(status_code=400, detail="Cycle detected in prerequisite graph")

    # Store in Neo4j
    concepts_result = await db.execute(select(Concept).where(Concept.id.in_(all_ids)))
    concepts = [
        {"id": c.id, "name": c.name, "subject": c.subject or ""}
        for c in concepts_result.scalars().all()
    ]
    await sync_concepts_to_neo4j(concepts, edges)
    return {"edges_added": len(edges)}
