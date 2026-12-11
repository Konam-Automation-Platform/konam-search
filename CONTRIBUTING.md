# Contributing

## Before changing code

- Read the architecture overview, API contract, and security baseline.
- Work within an agreed workstream and keep changes scoped.
- Prefer small, reviewable pull requests.
- Do not introduce paid services, production deployments, database migrations, or material scope changes without explicit approval.

## Engineering requirements

- Add or update tests for behaviour changes.
- Keep shared API schemas backward-compatible unless a versioned change is approved.
- Never commit credentials, tokens, private keys, personal data, or production datasets.
- Do not make crawlers bypass authentication, access controls, paywalls, robots directives, or applicable law.
- Treat fetched documents, HTML, scripts, archives, and metadata as untrusted input.
- Do not execute fetched content.
- Keep Tor-connected crawling isolated from public-facing services.

## Pull requests

Include:
1. Purpose and scope.
2. Workstream and milestone.
3. Test evidence.
4. Security and privacy impact.
5. Operational or cost impact.
6. Any API or schema compatibility notes.

CI must pass before merge. Production release requires a separate approval gate.
