# Search API contract — v1 baseline

This document defines the initial interface contract. It is a design baseline, not a claim that endpoints are already implemented.

## Search

`GET /api/v1/search`

Query parameters:

| Parameter | Type | Description |
|---|---|---|
| `q` | string | Required search query |
| `source` | enum | `all`, `surface`, `deep_public`, `onion`, `directory` |
| `type` | string | Optional content-type filter |
| `from` | date-time | Optional lower date bound |
| `to` | date-time | Optional upper date bound |
| `page` | integer | 1-based page number |
| `page_size` | integer | Bounded result count |

Example:

```http
GET /api/v1/search?q=renewable%20energy&source=all&page=1&page_size=10
```

## Result envelope

```json
{
  "query": "renewable energy",
  "source": "all",
  "page": 1,
  "page_size": 10,
  "total": 0,
  "results": [
    {
      "id": "opaque-document-id",
      "title": "Example title",
      "url": "https://example.org/resource",
      "snippet": "Short extracted excerpt.",
      "source_type": "surface",
      "content_type": "text/html",
      "discovered_at": "2026-01-01T00:00:00Z",
      "last_crawled_at": "2026-01-02T00:00:00Z",
      "relevance": 0.0,
      "safety": {
        "status": "unassessed"
      }
    }
  ]
}
```

The example is illustrative. Real responses must not fabricate source verification or safety assessments. Onion URLs must be handled and rendered safely.

## Supporting endpoints

- `GET /api/v1/sources`: enabled source categories and availability.
- `GET /api/v1/documents/{id}`: public document metadata and provenance.
- `GET /api/v1/stats`: aggregate public index statistics.
- `POST /api/v1/discover`: submit a candidate public URL for policy review; submission does not guarantee crawling.
- `POST /api/v1/reports`: submit an abuse or quality report.
- `GET /api/v1/health`: service health, with no secrets or sensitive internals.

## API requirements

- Validate and bound all query parameters.
- Apply pagination limits and rate limits.
- Use versioned schemas and stable error envelopes.
- Do not expose internal crawler controls through public endpoints.
- Protect administrative operations with authentication and authorization.
- Avoid logging raw sensitive query data by default.
- Treat all URLs and submitted content as untrusted.
