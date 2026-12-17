# Konam Search

Independent multi-source search and discovery infrastructure for the Konam ecosystem.

Konam Search is designed to search and discover:
- Surface-web pages that are publicly accessible.
- Public, unindexed resources discoverable through legitimate public interfaces.
- Publicly accessible Tor v3 onion services.
- Approved public entries supplied by Konam Directory.

It provides a standalone search experience and a documented API for Konam Browse, Konam Directory, and external developers.

## Project status

**Stage:** B0 — repository foundation  
**Status:** Architecture and contracts being established; no production deployment.

## Core principles

1. Independent operation: search remains usable without other Konam products.
2. API-first integration: products exchange data through documented contracts.
3. Parallel development: components work against stable schemas and test fixtures.
4. Privacy by design: collect only operationally necessary data.
5. Safe discovery: do not bypass authentication, access controls, paywalls, or legal restrictions.
6. Isolated crawling: untrusted content and Tor-connected workers are separated from public-facing services.
7. Cost-aware delivery: no paid infrastructure or production resources without approval.

## Planned components

- Web search interface and administration interface.
- Search API and query orchestration.
- Surface-web crawler.
- Public deep-web discovery connectors.
- Isolated Tor/onion crawler.
- Document extraction and normalisation.
- Search indexing and ranking.
- Konam Directory connector.
- Monitoring, abuse reporting, and operational controls.

## Repository layout

```text
apps/                  Web and administration applications
services/              API, crawlers, processing, ranking, connectors
packages/              Shared schemas, clients, utilities, security
infrastructure/        Deployment and runtime configuration
database/              Database migrations and seeds
tests/                 Unit, integration, security, end-to-end tests
docs/                  Architecture, API, security, operations, decisions
.github/workflows/     Continuous integration
```

The directories will be populated as their workstreams begin. This foundation does not imply that any crawler or production service is operational.

## Development

See:
- [Architecture](docs/architecture/overview.md)
- [API contract](docs/api/contract.md)
- [Security baseline](docs/security/baseline.md)
- [Development and contribution](CONTRIBUTING.md)
- [Architecture decision records](docs/decisions/)

## License

Apache License 2.0. See [LICENSE](LICENSE).

## Governance

- [Project Governance](docs/governance/PROJECT_GOVERNANCE.md)
- [Inherited KONAM and KAP Policies](docs/governance/INHERITED_POLICIES.md)
