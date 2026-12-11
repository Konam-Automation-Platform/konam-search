"""Konam Search API application."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi import Path as PathParam
from fastapi.responses import FileResponse

from . import __version__
from .provider import EmptySearchProvider, SearchProvider
from .schemas import (
    HealthResponse,
    SearchResponse,
    SearchStats,
    SourceStatus,
    SourceType,
)

app = FastAPI(
    title="Konam Search API",
    version=__version__,
    description="Versioned multi-source search API for Konam Search.",
    openapi_url="/api/v1/openapi.json",
    docs_url="/api/v1/docs",
    redoc_url=None,
)
app.state.search_provider = EmptySearchProvider()

SOURCE_MESSAGES = {
    SourceType.SURFACE: "Surface-web crawler is not connected yet.",
    SourceType.DEEP_PUBLIC: "Public deep-web discovery connectors are not connected yet.",
    SourceType.ONION: "The isolated Tor crawler is not connected yet.",
    SourceType.DIRECTORY: "Konam Directory public-record connector is not connected yet.",
}


def get_provider(request: Request) -> SearchProvider:
    return request.app.state.search_provider


@app.get("/", include_in_schema=False)
async def search_home() -> FileResponse:
    web_file = Path(__file__).resolve().parents[3] / "apps" / "web" / "index.html"
    return FileResponse(web_file, media_type="text/html")


@app.get("/api/v1/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    return HealthResponse(status="ok", service="konam-search-api", version=__version__)


@app.get("/api/v1/sources", response_model=list[SourceStatus], tags=["search"])
async def sources(request: Request) -> list[SourceStatus]:
    provider: SearchProvider = get_provider(request)
    counts = await provider.stats()
    return [
        SourceStatus(
            source_type=source,
            enabled=False,
            status="not_connected",
            indexed_documents=counts.get(source.value, 0),
            message=SOURCE_MESSAGES[source],
        )
        for source in (
            SourceType.SURFACE,
            SourceType.DEEP_PUBLIC,
            SourceType.ONION,
            SourceType.DIRECTORY,
        )
    ]


@app.get("/api/v1/search", response_model=SearchResponse, tags=["search"])
async def search(
    request: Request,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    source: SourceType = SourceType.ALL,
    content_type: Annotated[str | None, Query(alias="type", max_length=100)] = None,
    date_from: Annotated[datetime | None, Query(alias="from")] = None,
    date_to: Annotated[datetime | None, Query(alias="to")] = None,
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
) -> SearchResponse:
    query = q.strip()
    if not query:
        raise HTTPException(status_code=422, detail="Search query must contain non-whitespace text.")
    if date_from and date_to:
        start = date_from if date_from.tzinfo else date_from.replace(tzinfo=UTC)
        end = date_to if date_to.tzinfo else date_to.replace(tzinfo=timezone.utc)
        if start > end:
            raise HTTPException(status_code=422, detail="'from' must be earlier than or equal to 'to'.")

    provider: SearchProvider = get_provider(request)
    results, total = await provider.search(
        query=query,
        source=source,
        content_type=content_type,
        date_from=date_from,
        date_to=date_to,
        offset=(page - 1) * page_size,
        limit=page_size,
    )
    return SearchResponse(
        query=query,
        source=source,
        page=page,
        page_size=page_size,
        total=total,
        results=results,
    )


@app.get("/api/v1/documents/{document_id}", tags=["search"])
async def document(document_id: Annotated[str, PathParam(min_length=1, max_length=200)], request: Request):
    provider: SearchProvider = get_provider(request)
    result = await provider.get_document(document_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return result


@app.get("/api/v1/stats", response_model=SearchStats, tags=["system"])
async def stats(request: Request) -> SearchStats:
    provider: SearchProvider = get_provider(request)
    by_source = await provider.stats()
    return SearchStats(total_documents=sum(by_source.values()), by_source=by_source)
