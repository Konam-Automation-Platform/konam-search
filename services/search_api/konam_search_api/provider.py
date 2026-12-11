"""Search provider boundary; concrete indexes plug in behind this interface."""

from datetime import datetime
from typing import Protocol

from .schemas import SearchResult, SourceType


class SearchProvider(Protocol):
    async def search(
        self,
        *,
        query: str,
        source: SourceType,
        content_type: str | None,
        date_from: datetime | None,
        date_to: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[SearchResult], int]: ...

    async def get_document(self, document_id: str) -> SearchResult | None: ...

    async def stats(self) -> dict[str, int]: ...


class EmptySearchProvider:
    """Safe initial provider: reports no documents until a real index is connected."""

    async def search(
        self,
        *,
        query: str,
        source: SourceType,
        content_type: str | None,
        date_from: datetime | None,
        date_to: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[SearchResult], int]:
        del query, source, content_type, date_from, date_to, offset, limit
        return [], 0

    async def get_document(self, document_id: str) -> SearchResult | None:
        del document_id
        return None

    async def stats(self) -> dict[str, int]:
        return {
            SourceType.SURFACE.value: 0,
            SourceType.DEEP_PUBLIC.value: 0,
            SourceType.ONION.value: 0,
            SourceType.DIRECTORY.value: 0,
        }
