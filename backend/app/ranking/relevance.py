"""Decides whether a hit is about the part the user asked for."""

from app.models import DocumentHit
from app.normalize.query import NormalizedQuery
from app.normalize.text import normalize  # re-exported: older imports of normalize from here keep working


def is_relevant(hit: DocumentHit, query: NormalizedQuery) -> bool:
    """True if the hit's part number starts with any of the query's prefixes."""
    part = normalize(hit.part_number)
    return any(part.startswith(prefix) for prefix in query.prefixes)

