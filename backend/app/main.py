""" 
FastAPI application entry point 
Run from backend/ 
Run with `uvicorn app.main:app --reload` to start the server.
"""


from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, Query, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import get_settings
from app.models import PartInfo
from app.ranking.ranker import RankedHit
from app.search import SearchService
from app.sources.digi_key import DigiKeyAdapter


class HitOut(BaseModel):
    """One document in the API response. Flat, so the web page can read hit.title, hit.url, ..."""

    title: str
    document_type: str
    url: str
    manufacturer: str
    part_number: str
    source: str
    score: int
    group: str                 # "chip" or "related"
    official: bool             # on the manufacturer's own website
    is_pdf: bool
    variants: list[str]        # every part number that shares this document

    @classmethod
    def from_ranked(cls, r: RankedHit) -> "HitOut":
        h = r.hit
        return cls(
            title=h.title, document_type=h.document_type.value, url=h.url,
            manufacturer=h.manufacturer, part_number=h.part_number, source=h.source,
            score=r.score, group=r.group, official=r.official, is_pdf=r.pdf, variants=list(r.variants),
        )


class SearchResponse(BaseModel):
    """ The Json response returned by the /search endpoint. """

    query: str
    hits: list[HitOut]
    parts: list[PartInfo]      # product details: photo, price, stock, specs, compliance
    errors: list[str]

@asynccontextmanager
async def lifespan(app: FastAPI):
    """ Lifespan context manager for FastAPI. Creates and cleans up resources. """

    settings = get_settings()
    # Create a single httpx.AsyncClient for all requests to sources.
    async with httpx.AsyncClient(timeout=15) as client:
        # Create the search service with all adapters.
        app.state.search_service = SearchService([DigiKeyAdapter(settings, client)])
        yield  # run the application    
    # leaving the "async with" closes the client's connections cleanly


app = FastAPI(title="Silivance", description="Know your silicon. Build with confidence.", lifespan=lifespan)

def get_search_service(request: Request) -> SearchService:
    """Dependency: hands each request the service created at startup."""
    return request.app.state.search_service

@app.get("/api/health")
async def health() -> dict:
    return {"status" : "OK"} 

@app.get("/api/search", response_model=SearchResponse)
async def search(
            q: str = Query(min_length=2, max_length=100, description="Part number, eg stm32 f407"),
            service: SearchService = Depends(get_search_service),
        ) -> SearchResponse: 

    result = await service.search(q.strip())

    return SearchResponse(
        query=result.query,
        hits=[HitOut.from_ranked(r) for r in result.hits],
        parts=result.parts,
        errors=result.errors,
    )


# Serve the web page from the top-level frontend/ folder (next to backend/).
# Mounted last so that /api/* endpoints take precedence over static files.

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend" 
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
