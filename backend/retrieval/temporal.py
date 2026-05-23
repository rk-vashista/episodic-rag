"""
Temporal relevance scorer.
Implements: TemporalRelevance = 1 / (1 + DaysSinceCreation)
as defined in the PRD.
"""

from datetime import datetime, timezone
from typing import List


def temporal_score(created_at: datetime) -> float:
    """
    Compute temporal relevance for a memory chunk.

    Score range: (0, 1]
    - Score = 1.0  → created today (maximum recency)
    - Score → 0    → very old memory

    Formula: 1 / (1 + days_since_creation)
    """
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    now = datetime.now(tz=timezone.utc)
    days = max(0, (now - created_at).total_seconds() / 86400)
    return 1.0 / (1.0 + days)


def apply_temporal_scores(results: List[dict]) -> List[dict]:
    """
    Add 'temporal_score' field to each result dict.
    Expects results to have a 'created_at' datetime field.
    """
    for r in results:
        r["temporal_score"] = temporal_score(r["created_at"])
    return results
