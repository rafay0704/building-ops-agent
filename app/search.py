"""Hybrid search that respects permissions.

Keyword search finds exact things (error codes, names).
Vector search finds the same meaning in different words.
We run both, then merge the two rankings.
"""

from dataclasses import dataclass

from app.db import connect, embed_query


@dataclass(frozen=True)
class Hit:
    source: str
    content: str


def keyword_search(conn, query: str, role: str, limit: int = 10) -> list[Hit]:
    # The role filter is inside the SQL, so a forbidden document never leaves the database.
    rows = conn.execute(
        """
        SELECT source, content
        FROM chunks, websearch_to_tsquery('english', %(q)s) AS q
        WHERE tsv @@ q AND %(role)s = ANY(allowed_roles)
        ORDER BY ts_rank(tsv, q) DESC
        LIMIT %(limit)s
        """,
        {"q": query, "role": role, "limit": limit},
    ).fetchall()
    return [Hit(*r) for r in rows]


def vector_search(conn, query: str, role: str, limit: int = 10) -> list[Hit]:
    # The question becomes 384 numbers. <=> is the distance between two meanings (smaller = closer).
    rows = conn.execute(
        """
        SELECT source, content
        FROM chunks
        WHERE %(role)s = ANY(allowed_roles)
        ORDER BY embedding <=> %(v)s
        LIMIT %(limit)s
        """,
        {"v": embed_query(query), "role": role, "limit": limit},
    ).fetchall()
    return [Hit(*r) for r in rows]


def merge(rankings: list[list[Hit]], k: int = 60) -> list[Hit]:
    # Reciprocal Rank Fusion: a page earns points from every list it appears in,
    # and more points the higher it is. Pages both searches like come out on top.
    points: dict[Hit, float] = {}
    for hits in rankings:
        for position, hit in enumerate(hits, start=1):
            points[hit] = points.get(hit, 0) + 1 / (k + position)
    return sorted(points, key=points.get, reverse=True)


def search(query: str, role: str, limit: int = 3) -> list[Hit]:
    with connect() as conn:
        return merge([keyword_search(conn, query, role), vector_search(conn, query, role)])[:limit]
