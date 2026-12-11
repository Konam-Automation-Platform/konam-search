from datetime import datetime, timezone

from fastapi.testclient import TestClient

from konam_search_api.main import app
from konam_search_api.schemas import SearchResult, SourceType


client = TestClient(app)


class SampleProvider:
    async def search(self, *, query, source, content_type, date_from, date_to, offset, limit):
        item = SearchResult(
            id="sample-1",
            title="Renewable energy overview",
            url="https://example.org/energy",
            snippet="A public example document.",
            source_type=SourceType.SURFACE,
            content_type="text/html",
            discovered_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            relevance=0.92,
        )
        return ([item][offset : offset + limit], 1)

    async def get_document(self, document_id):
        return None

    async def stats(self):
        return {"surface": 1, "deep_public": 0, "onion": 0, "directory": 0}


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_search_returns_honest_empty_index_by_default() -> None:
    response = client.get("/api/v1/search", params={"q": "renewable energy"})
    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["results"] == []


def test_search_rejects_whitespace_query() -> None:
    response = client.get("/api/v1/search", params={"q": "   "})
    assert response.status_code == 422


def test_search_enforces_page_size_limit() -> None:
    response = client.get("/api/v1/search", params={"q": "energy", "page_size": 100})
    assert response.status_code == 422


def test_search_rejects_reversed_date_range() -> None:
    response = client.get(
        "/api/v1/search",
        params={"q": "energy", "from_": "2026-02-01T00:00:00Z", "to": "2026-01-01T00:00:00Z"},
    )
    assert response.status_code == 422


def test_source_status_is_explicitly_not_connected() -> None:
    response = client.get("/api/v1/sources")
    assert response.status_code == 200
    assert len(response.json()) == 4
    assert all(source["enabled"] is False for source in response.json())


def test_stats_endpoint() -> None:
    response = client.get("/api/v1/stats")
    assert response.status_code == 200
    assert response.json()["total_documents"] == 0


def test_unknown_document_returns_404() -> None:
    response = client.get("/api/v1/documents/not-found")
    assert response.status_code == 404


def test_search_page_is_served() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Konam Search" in response.text


def test_search_uses_injected_provider() -> None:
    app.state.search_provider = SampleProvider()
    try:
        response = client.get("/api/v1/search", params={"q": "energy", "source": "surface"})
        assert response.status_code == 200
        assert response.json()["total"] == 1
        assert response.json()["results"][0]["id"] == "sample-1"
    finally:
        from konam_search_api.provider import EmptySearchProvider

        app.state.search_provider = EmptySearchProvider()
