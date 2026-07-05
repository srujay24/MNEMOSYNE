"""Neo4j client for graph operations."""
from typing import Optional

from neo4j import AsyncGraphDatabase
from config import settings

_driver: Optional[AsyncGraphDatabase.driver] = None


async def get_neo4j_driver():
    """Get or create Neo4j driver."""
    global _driver
    if _driver is None:
        _driver = AsyncGraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
    return _driver


async def close_neo4j():
    """Close Neo4j driver."""
    global _driver
    if _driver:
        await _driver.close()
        _driver = None


async def init_neo4j_schema():
    """Initialize Neo4j schema (indexes, constraints)."""
    driver = await get_neo4j_driver()
    async with driver.session() as session:
        await session.run(
            "CREATE CONSTRAINT concept_id IF NOT EXISTS FOR (c:Concept) REQUIRE c.id IS UNIQUE"
        )
        await session.run(
            "CREATE INDEX concept_subject IF NOT EXISTS FOR (c:Concept) ON (c.subject)"
        )
        await session.run(
            "CREATE INDEX student_id IF NOT EXISTS FOR (s:Student) ON (s.id)"
        )
