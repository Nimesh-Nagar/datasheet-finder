from abc import ABC, abstractmethod
from app.models import DocumentHit

class SourceAdapter(ABC):
    """Abstract base class for a source adapter that fetches documents from a specific source."""

    name : str  # Name of the source adapter, e.g., "digikey" or "mouser"

    @abstractmethod
    async def search(self, query: str) -> list[DocumentHit]:
        """Search for documents matching the query and return a list of DocumentHit objects."""
        pass