# Konam Search architecture overview

## Mission

Konam Search is an independent search and discovery platform for surface-web content, publicly accessible unindexed resources, public Tor v3 onion services, and approved public Konam Directory records.

## System boundaries

The platform is a monorepo with independently deployable services. Its public search API and web interface must remain operational when individual crawler workers or ecosystem integrations are unavailable.

### Logical services

- **Web application:** public search experience.
- **Admin application:** authenticated operational controls.
- **Search API:** query validation, source selection, result aggregation, pagination.
- **Crawl orchestrator:** schedules and dispatches bounded discovery jobs.
- **Surface crawler:** retrieves eligible public HTTP/HTTPS pages.
- **Deep-web discovery:** discovers eligible resources via public sitemaps, public APIs, catalogues, links, and user-submitted public URLs.
- **Onion crawler:** isolated worker environment for public onion services over Tor.
- **Document processor:** extracts, normalises, classifies, and deduplicates untrusted documents.
- **Index manager:** updates and removes search documents.
- **Ranking engine:** source-aware relevance and quality ranking.
- **Directory connector:** consumes approved public records through a documented Directory API.

## Data flow

1. A source is discovered or explicitly submitted.
2. Policy checks validate eligibility, scope, exclusions, and crawl budget.
3. The orchestrator schedules a bounded job.
4. An isolated worker fetches eligible content.
5. The processor extracts text and metadata without executing fetched content.
6. Deduplication and safety checks run.
7. Eligible records are indexed with provenance and timestamps.
8. The Search API retrieves and ranks results.
9. Results identify their source type and freshness.

## Source categories

- `surface`: publicly accessible conventional web resources.
- `deep_public`: publicly accessible resources not commonly represented in conventional indexes.
- `onion`: publicly accessible Tor v3 onion resources.
- `directory`: approved public Konam Directory records.

The deep web is not synonymous with illicit or restricted content. Konam Search does not bypass authentication, paywalls, access controls, or technical restrictions.

## Integration boundaries

- Konam Browse uses the versioned Search API as a configurable search provider.
- Konam Directory remains authoritative for its submissions, moderation, and verification. Search consumes only approved public records.
- External developers use documented, authenticated API access where required.
- No product receives direct credentials to another product's database.

## Reliability and isolation

- Search API availability is independent of crawler availability.
- Crawlers use bounded queues, timeouts, concurrency, and per-origin budgets.
- Tor workers are isolated from public-facing services and ordinary crawler workers.
- Fetched content is untrusted. No downloaded scripts, binaries, macros, or documents are automatically executed.
- Indexing failures must not corrupt authoritative source metadata.

## Initial implementation posture

B0 establishes contracts, tests, and repository controls only. It does not deploy services, provision databases, launch crawlers, or create paid resources.
