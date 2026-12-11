# B3 — Public deep-web discovery

## Purpose

Discover candidate URLs from explicitly registered, publicly accessible catalogues that may not be surfaced by conventional search engines. Supported catalogue formats are XML sitemaps, RSS, Atom, and a small JSON catalogue contract. Discovery produces URL candidates and provenance metadata; it does not fetch candidate pages or claim that they are indexed.

## Source registration and policy

Only catalogue records explicitly registered and enabled by an operator may be used. A production registry should record publisher identity, catalogue URL, source type, terms/licence review, review date, and enabled state. Arbitrary user-supplied catalogue endpoints must not be fetched automatically. Catalogue fetch adapters must use bounded GET requests, no cookies or credentials, no redirects, robots-compliant user-agent behavior, timeouts, and DNS-pinned public destinations.

Every candidate URL is independently passed through the public URL validator. Private/local destinations, malformed URLs, unsupported schemes, and duplicates are discarded. Discovery does not grant permission to crawl a publisher's entire domain; candidates must still pass the Surface crawler's robots and crawl-budget policy before page retrieval.

## Limits and parsing

- Catalogue body limit: 2 MB maximum.
- Candidate limit: 500 maximum per catalogue.
- Supported MIME types: XML, RSS, Atom, and JSON/feed+json.
- DTD/entity declarations are rejected; no external entity resolution is used.
- Only HTTP/HTTPS candidate URLs are retained.
- Provenance includes publisher, catalogue URL, discovery method, and optional title/description/content metadata.

## Shared indexing boundary

The DiscoveredURL contract is a discovery queue item, not an indexed search result. A future orchestrator may pass eligible candidates to the Surface crawl pipeline. The document processor/index adapter remains responsible for canonical document metadata, deduplication, and index writes.

## Not included in B3

No broad web scraping, hidden-service access, authentication, paywall or access-control bypass, live catalogue registry, scheduler, persistent queue, production HTTP client, database migration, or deployment is included. Live adapters must be reviewed for SSRF/DNS rebinding, redirects, robots compliance, per-origin rate limits, content safety, takedown handling, and publisher terms before activation.
