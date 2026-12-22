"""Decides whether a hit is about the part the user asked for."""

from app.models import DocumentHit, PartInfo
from app.normalize.query import NormalizedQuery
from app.normalize.text import normalize  # re-exported: older imports of normalize from here keep working


def is_relevant(hit: DocumentHit, query: NormalizedQuery) -> bool:
    """True if the hit's part number starts with any of the query's prefixes."""
    part = normalize(hit.part_number)
    return any(part.startswith(prefix) for prefix in query.prefixes)


def is_relevant_part(part: PartInfo, query: NormalizedQuery) -> bool:
    """True if the part itself, its family, or the chip on it (for boards) matches the query.

    FRDM-MCXN236 is relevant for "MCXN236" because DigiKey says its utilized IC is MCXN236.
    """
    names = (part.part_number, part.base_product, part.utilized_ic)
    return any(
        normalize(name).startswith(prefix)
        for name in names if name
        for prefix in query.prefixes
    )
