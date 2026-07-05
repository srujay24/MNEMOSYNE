"""Graph engine - propagation, cascade risk (FR-5, PDR §8.5)."""
from graph_engine.core import (
    build_graph_from_edges,
    compute_propagated_recall,
    find_cascade_risk_concepts,
)
from graph_engine.neo4j_sync import sync_concepts_to_neo4j, load_graph_from_neo4j

__all__ = [
    "build_graph_from_edges",
    "compute_propagated_recall",
    "find_cascade_risk_concepts",
    "sync_concepts_to_neo4j",
    "load_graph_from_neo4j",
]
