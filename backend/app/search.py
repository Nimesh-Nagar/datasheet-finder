""" The Orchestrator: Runs every source in parallel and merges their results. """

import asyncio
import logging 
from dataclasses import dataclass, field

from app.models import DocumentHit 
from app.ranking.relevance import is_relevant
from app.sources.base import SourceAdapter, SourceError 


@dataclass
class SeacrchResult:
    """ what one search produces: a list of hits and a list of errors """

    query: str
    hits: list[DocumentHit] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

class SearchService:
    """Runs all sources (Adapters) in parallel and merges their results."""

    def __init__(self, adapters: list[SourceAdapter]) -> None:
        self._adapters = adapters

    async def search(self, query: str) -> SeacrchResult:
        # Start every adapter's search at once and wait for all of them.
        # return_exceptions=True: one failing source doesn't cancel the others
       
        tasks = [adapter.search(query) for adapter in self._adapters]
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)

        result = SeacrchResult(query=query)
        seen_urls: set[str] = set()

        for adapter, outcome in zip(self._adapters, outcomes):
            if isinstance(outcome, SourceError):
                logging.warning("Source {adapter.name} failed: {outcome}")
                result.errors.append(f"{adapter.name} is unavailable")
                
                continue
    
            if isinstance(outcome, BaseException):
                logging.error("Source {adapter.name} raised an error: {outcome}")
                raise outcome  # re-raise, this is unexpected. bug in our code, not the source. Let it crash the server so we notice and fix it. 
    
            for hit in outcome:
                if is_relevant(hit, query) and hit.url not in seen_urls: 
                    seen_urls.add(hit.url)
                    result.hits.append(hit)

        return result

    