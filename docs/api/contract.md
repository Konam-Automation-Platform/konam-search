# Search API contract — v1

This contract is implemented by the initial FastAPI service. Source connectors and a persistent search index are not yet connected, so the default provider returns an empty result set.

## Search

`GET /api/v1/search`

| Parameter | Type | Description |
|---|---|---|
| `q` | string | Required, 1–200 characters after trimming |
| `source` | enum | `all`, `surface`, `deep_public`, `onion`, `directory` |
| `type` | string | Optional content-type filter |
| `from` | date-time | Optional inclusive lower date bound |
| `to` | date-time | Optional inclusive upper date bound |
| `page` | integer | 1-based; minimum 1 |
| `page_size` | integer | 1–50; default 10 |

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
  "results": []
}
```

When documents are indexed, each result includes an opaque ID, title, URL, snippet, source type, content type, optional discovery/crawl timestamps, a bounded relevance score, and a safety assessment. Empty results mean this service's connected index has no matching documents; they do not mean that the wider web has no matching information.

## Supporting endpoints

- `GET /api/v1/sources`: source categories and connection status.
- `GET /api/v1/documents/{id}`: public document metadata; returns 404 when absent.
- `GET /api/v1/stats`: aggregate public index counts.
- `GET /api/v1/health`: service health without secrets or sensitive internals.
- `GET /api/v1/docs`: interactive OpenAPI documentation.
- `GET /`: initial browser search interface.

## Current source state

All four source categories are returned as `not_connected` until their respective connectors are implemented. The initial implementation must not claim that a source is indexed or available when it is not.

## API requirements

- Validate and bound all query parameters.
- Apply pagination limits and rate limits before public release.
- Use versioned schemas and stable error envelopes.
- Do not expose internal crawler controls through public endpoints.
- Protect administrative operations with authentication and authorization.
- Avoid logging raw sensitive query data by default.
- Treat all URLs and submitted content as untrusted.
- Keep Tor-connected crawling isolated from public-facing services.
