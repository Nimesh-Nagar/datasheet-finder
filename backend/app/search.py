""" The Orchestrator: Runs every source in parallel and merges their results. """

import asyncio
import logging 
from dataclasses import dataclass, field

from app.models import DocumentHit 
from app.ranking.ranker import RankedHit, Ranker
from app.ranking.relevance import is_relevant
from app.sources.base import SourceAdapter, SourceError 
from app.normalize.query import QueryNormalizer

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """ what one search produces: a list of hits and a list of errors """

    query: str
    hits: list[RankedHit] = field(default_factory=list)  # best first
    errors: list[str] = field(default_factory=list)
    raw_count: int = 0                                   # hits before filtering (for diagnostics)

class SearchService:
    """Runs all sources (Adapters) in parallel and merges their results."""

    def __init__(
        self,
        adapters: list[SourceAdapter],
        normalizer: QueryNormalizer | None = None,
        ranker: Ranker | None = None,
    ) -> None:
        self._adapters = adapters
        self._normalizer = normalizer if normalizer is not None else QueryNormalizer()
        self._ranker = ranker if ranker is not None else Ranker()

    async def search(self, query: str) -> SearchResult:
        normalized = self._normalizer.normalize(query)  # once per query, not once per source

        # One job per (source, search term): usually 1 term, 2+ when an alias applies.
        jobs = [(adapter, term) for adapter in self._adapters for term in normalized.search_terms]

        # Start every job at once and wait for all of them.
        # return_exceptions=True: one failing source doesn't cancel the others.
        outcomes = await asyncio.gather(
            *(adapter.search(term) for adapter, term in jobs),
            return_exceptions=True,
        )

        result = SearchResult(query=query)
        by_url: dict[str, list[DocumentHit]] = {}  # one entry per document; several parts may share it

        for (adapter, term), outcome in zip(jobs, outcomes):
            if isinstance(outcome, SourceError):
                logger.warning("Source %s failed for %r: %s", adapter.name, term, outcome)
                message = f"{adapter.name} is unavailable"
                if message not in result.errors:  # report each source once, not once per term
                    result.errors.append(message)
                continue
    
            if isinstance(outcome, BaseException):
                raise outcome  # re-raise, this is unexpected. bug in our code, not the source. Let it crash the server so we notice and fix it. 
    
            result.raw_count += len(outcome)
            for hit in outcome:
                if is_relevant(hit, normalized):
                    by_url.setdefault(hit.url, []).append(hit)

        result.hits = self._ranker.rank(list(by_url.values()), normalized)
        return result

    