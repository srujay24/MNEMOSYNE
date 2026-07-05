"""
Graph engine - propagation and cascade risk (FR-5, PDR §8.5).

Propagation: P_i' = P_i × Π P_parent^w (weighted product of parent recall)
Cascade risk: concepts with critical parents below threshold.
"""
from typing import Optional

import networkx as nx


def build_graph_from_edges(edges: list[tuple[int, int, float]]) -> nx.DiGraph:
    """Build directed graph from (source, target, weight) edges."""
    G = nx.DiGraph()
    for source, target, weight in edges:
        G.add_edge(source, target, weight=weight)
    return G


def compute_propagated_recall(
    G: nx.DiGraph,
    recall_map: dict[int, float],
) -> dict[int, float]:
    """
    Compute propagated recall: P_i' = P_i × Π P_parent^w.

    For each node, multiply its base recall by weighted product of parent recalls.
    """
    propagated = {}
    for node in nx.topological_sort(G):
        base = recall_map.get(node, 0.5)  # default 0.5 if unknown
        parents = list(G.predecessors(node))
        if not parents:
            propagated[node] = base
            continue
        product = 1.0
        for p in parents:
            w = G.edges[p, node].get("weight", 1.0)
            p_recall = propagated.get(p, recall_map.get(p, 0.5))
            product *= pow(p_recall, w)
        propagated[node] = base * product
    return propagated


def find_cascade_risk_concepts(
    G: nx.DiGraph,
    propagated_recall: dict[int, float],
    threshold: float = 0.5,
) -> set[int]:
    """
    Find concepts at cascade risk: any parent has propagated recall below threshold.
    """
    at_risk = set()
    for node in G.nodes():
        parents = list(G.predecessors(node))
        for p in parents:
            if propagated_recall.get(p, 1.0) < threshold:
                at_risk.add(node)
                break
    return at_risk


def validate_no_cycles(edges: list[tuple[int, int, float]]) -> bool:
    """Validate that adding these edges does not create a cycle."""
    G = nx.DiGraph()
    for s, t, w in edges:
        G.add_edge(s, t, weight=w)
    try:
        nx.find_cycle(G)
        return False  # cycle found
    except nx.NetworkXNoCycle:
        return True
