"""The contract every document source must follow."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.models import DocumentHit, PartInfo


class SourceError(Exception):
    """A source failed (network, auth, bad response). Not used for 'no results'."""


@dataclass
class SourceResult:
    """What one source returns for one search term.

    documents: files (datasheets, manuals, ...).
    parts: product information (photo, price, stock, specs). Optional: a vendor-site
           scraper may only find documents, while DigiKey returns both.
    """

    documents: list[DocumentHit] = field(default_factory=list)
    parts: list[PartInfo] = field(default_factory=list)


class SourceAdapter(ABC):
    """Base class for all sources: DigiKey, Mouser, vendor websites, ..."""

    name: str  # set by each subclass, e.g. "digikey"

    @abstractmethod
    async def search(self, query: str) -> SourceResult:
        """Find documents (and, if the source has them, part details) for a query.

        Returns an empty SourceResult when nothing is found.
        Raises SourceError when the source itself fails.
        Never returns None.
        """
        pass 