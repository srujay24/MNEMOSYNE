"""Sync concept graph between Neo4j and NetworkX."""
from typing import Optional

import networkx as nx

from config import settings

try:
    from neo4j import AsyncGraphDatabase
    from neo4j import GraphDatabase
except ImportError:
    AsyncGraphDatabase = None
    GraphDatabase = None


async def sync_concepts_to_neo4j(
    concepts: list[dict],
    edges: list[tuple[int, int, float]],
    driver=None,
):
    """
    Sync concepts and prerequisite edges to Neo4j.
    concepts: [{"id": int, "name": str, "subject": str}]
    edges: [(source_id, target_id, weight), ...]
    """
    if driver is None and AsyncGraphDatabase:
        driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )

    if driver is None:
        return

    async with driver.session() as session:
        for c in concepts:
            await session.run(
                """
                MERGE (c:Concept {id: $id})
                SET c.name = $name, c.subject = $subject
                """,
                id=c["id"],
                name=c.get("name", ""),
                subject=c.get("subject", ""),
            )
        for s, t, w in edges:
            await session.run(
                """
                MATCH (a:Concept {id: $src}), (b:Concept {id: $tgt})
                MERGE (a)-[r:PREREQUISITE]->(b)
                SET r.weight = $weight
                """,
                src=s,
                tgt=t,
                weight=w,
            )


async def load_graph_from_neo4j(driver=None) -> nx.DiGraph:
    """Load concept graph from Neo4j as NetworkX DiGraph."""
    if driver is None and AsyncGraphDatabase:
        driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )

    G = nx.DiGraph()
    if driver is None:
        return G

    async with driver.session() as session:
        result = await session.run(
            """
            MATCH (a:Concept)-[r:PREREQUISITE|DEPENDS_ON]->(b:Concept)
            RETURN a.id AS src, b.id AS tgt, r.weight AS weight
            """
        )
        async for record in result:
            w = record["weight"] or 1.0
            G.add_edge(record["src"], record["tgt"], weight=float(w))
    return G


async def delete_prerequisite_edge(source_id: int, target_id: int, driver=None) -> None:
    """Remove a single PREREQUISITE edge from Neo4j."""
    if driver is None and AsyncGraphDatabase:
        driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
    if driver is None:
        return
    async with driver.session() as session:
        await session.run(
            """
            MATCH (a:Concept {id: $src})-[r:PREREQUISITE]->(b:Concept {id: $tgt})
            DELETE r
            """,
            src=source_id,
            tgt=target_id,
        )


def load_graph_sync() -> nx.DiGraph:
    """Synchronous load of graph from Neo4j (for Celery workers)."""
    if GraphDatabase is None:
        return nx.DiGraph()
    driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )
    G = nx.DiGraph()
    try:
        with driver.session() as session:
            result = session.run(
                """
                MATCH (a:Concept)-[r:PREREQUISITE|DEPENDS_ON]->(b:Concept)
                RETURN a.id AS src, b.id AS tgt, r.weight AS weight
                """
            )
            for record in result:
                w = record["weight"] or 1.0
                G.add_edge(record["src"], record["tgt"], weight=float(w))
    finally:
        driver.close()
    return G
