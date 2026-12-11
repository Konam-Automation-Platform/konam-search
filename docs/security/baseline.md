# Security and privacy baseline

## Trust boundaries

Search results, submitted URLs, fetched pages, HTML, metadata, documents, archives, scripts, and external API responses are untrusted.

## Crawling controls

- Do not bypass authentication, paywalls, access controls, robots directives, or applicable law.
- Validate schemes and destinations; block loopback, private, link-local, multicast, and cloud metadata destinations where applicable.
- Revalidate destinations after DNS resolution and redirects to mitigate SSRF and DNS rebinding.
- Restrict redirects, response sizes, decompression ratios, MIME types, connection timeouts, and total fetch duration.
- Enforce per-origin concurrency and request budgets.
- Never execute fetched JavaScript, binaries, macros, or document active content.
- Store only the minimum content and metadata required for search and policy compliance.

## Tor isolation

- Run onion crawling in a dedicated, least-privilege worker environment.
- Do not expose the Tor control interface to public networks.
- Do not route ordinary application traffic through the crawler's Tor process.
- Apply strict CPU, memory, bandwidth, storage, and job-duration limits.
- Keep crawler workers unable to access production secrets or internal service networks.
- Record provenance and operational events without collecting unnecessary user-identifying data.

## Application security

- Keep secrets in deployment secret stores; never commit credentials.
- Use least-privilege service identities and scoped API credentials.
- Require authentication and authorization for administration.
- Apply rate limits, request validation, output encoding, and secure headers.
- Protect logs and telemetry from secrets and unnecessary personal data.
- Provide abuse reporting, source exclusion, and takedown workflows.

## Privacy

- Minimise query retention and avoid associating searches with identity unless strictly necessary for an explicitly requested account feature.
- Publish clear retention and deletion policies before public launch.
- Do not claim anonymity merely because a service uses Tor.
- Do not expose private Directory submissions or verification evidence.

## Release gate

Before any production crawler or public release, complete threat modelling, SSRF testing, isolation verification, abuse/takedown testing, dependency review, secrets scanning, and operational incident procedures.
