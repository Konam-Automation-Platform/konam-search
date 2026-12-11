"""Versioned public API schemas."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class SourceType(str, Enum):
    ALL = "all"
    SURFACE = "surface"
    DEEP_PUBLIC = "deep_public"
    ONION = "onion"
    DIRECTORY = "directory"


class SafetyAssessment(BaseModel):
    status: str = "unassessed"


class SearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    url: HttpUrl
    snippet: str
    source_type: SourceType
    content_type: str
    discovered_at: datetime | None = None
    last_crawled_at: datetime | None = None
    relevance: float = Field(ge=0, le=1)
    safety: SafetyAssessment = Field(default_factory=SafetyAssessment)


class SearchResponse(BaseModel):
    query: str
    source: SourceType
    page: int
    page_size: int
    total: int
    results: list[SearchResult]


class SourceStatus(BaseModel):
    source_type: SourceType
    enabled: bool
    status: str
    indexed_documents: int
    message: str


class SearchStats(BaseModel):
    total_documents: int
    by_source: dict[str, int]


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
