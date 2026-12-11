# ADR 0001: Independent platform and API-based integrations

- **Status:** Accepted as B0 architecture baseline
- **Date:** 2026-12-11

## Context

Konam Search must support several discovery environments and integrate with Konam Browse and Konam Directory without making any one product a runtime dependency for the others.

## Decision

Build Konam Search as an independent monorepo with independently deployable services and versioned APIs. Keep Directory authoritative for its own moderation and verification data. Keep crawling separate from public-facing search services. Treat Tor crawling as a separately isolated workload.

## Consequences

- Each product can evolve and deploy independently.
- Integrations require documented API contracts and explicit credentials.
- Search can remain available when a crawler or connector is unavailable.
- Operational complexity is higher than a single tightly coupled application.
- Cross-service contracts and integration tests become mandatory.
