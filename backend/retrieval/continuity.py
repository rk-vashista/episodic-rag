"""
Context continuity scorer.
Boosts chunks whose neighbors (adjacent or semantically related chunks)
also appear in the result set — rewarding coherent episodic clusters.
"""

from typing import List
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def apply_continuity_scores(
    session: AsyncSession,
    results: List[dict],
) -> List[dict]:
    """
    For each retrieved chunk, check how many of its relationships
    (adjacent / semantic neighbors) also appear in the result set.

    Continuity Score = matched_neighbors / max(total_neighbors, 1)
    Range: [0, 1]
    """
    if not results:
        return results

    result_ids = [r["id"] for r in results]
    result_id_set = set(result_ids)

    if not result_ids:
        for r in results:
            r["continuity_score"] = 0.0
        return results

    # Fetch all relationship neighbors for the retrieved chunks.
    # asyncpg rejects :param::type cast syntax — inline UUIDs as a SQL array literal.
    # Safe: UUIDs contain only hex chars and hyphens.
    ids_literal = "ARRAY[" + ",".join(f"'{id}'" for id in result_ids) + "]::uuid[]"

    sql = f"""
        SELECT
            source_id::text AS chunk_id,
            target_id::text AS neighbor_id
        FROM relationships
        WHERE source_id = ANY({ids_literal})

        UNION ALL

        SELECT
            target_id::text AS chunk_id,
            source_id::text AS neighbor_id
        FROM relationships
        WHERE target_id = ANY({ids_literal})
    """

    result = await session.execute(text(sql))
    rows = result.mappings().all()

    # Build neighbor map: chunk_id -> list of neighbor_ids
    neighbor_map: dict[str, List[str]] = {}
    for row in rows:
        cid = row["chunk_id"]
        nid = row["neighbor_id"]
        neighbor_map.setdefault(cid, []).append(nid)

    # Score each chunk
    for r in results:
        cid = r["id"]
        neighbors = neighbor_map.get(cid, [])
        if not neighbors:
            r["continuity_score"] = 0.0
        else:
            # How many neighbors are also in the result set?
            matched = sum(1 for n in neighbors if n in result_id_set)
            r["continuity_score"] = matched / len(neighbors)

    return results
