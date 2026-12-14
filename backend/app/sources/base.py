"""The contract every document source must follow."""

from abc import ABC, abstractmethod

from app.models import DocumentHit


class SourceError(Exception):
    """A source failed (network, auth, bad response). Not used for 'no results'."""


class SourceAdapter(ABC):
    """Base class for all sources: DigiKey, Mouser, vendor websites, ..."""

    name: str  # set by each subclass, e.g. "digikey"

    @abstractmethod
    async def search(self, query: str) -> list[DocumentHit]:
        """Find documents for a query.

        Returns an empty list when nothing is found.
        Raises SourceError when the source itself fails.
        Never returns None.
        """
        pass 