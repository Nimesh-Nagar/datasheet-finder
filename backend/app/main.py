""" 
FastAPI application entry point 
Run from backend/ 
Run with `uvicorn app.main:app --reload` to start the server.
"""


from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Depends, Request, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel 
from pathlib import Path

from app.config import get_settings
from app.models import DocumentHit
from app.search import SearchService 
from app.sources.digi_key import DigiKeyAdapter


class SearchResponse(BaseModel):
    """ The Json response returned by the /search endpoint. """

    query: str
    hits: list[DocumentHit]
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


app = FastAPI(title="Datasheet Finder", lifespan=lifespan)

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

    return SearchResponse(query=result.query, hits=result.hits, errors=result.errors)


# serve the webpage from the toplevel of the backend directory, which is where the frontend/ is placed
# Mounted last so that /api/* endpoints take precedence over static files.

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend" 
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
