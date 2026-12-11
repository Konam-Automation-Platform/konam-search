# B2 — Surface-web discovery pipeline

## Current scope

B2 adds a policy-first, one-page crawl pipeline behind injected DNS, fetch, robots-policy, and index-sink adapters. It validates HTTP(S) URLs, rejects credentials and non-standard ports, checks all resolved addresses for public routability, requires an affirmative robots-policy decision, rejects redirects, bounds response bytes, accepts HTML/XHTML only, and extracts plain text and basic metadata without executing page scripts.

## Deliberate deployment boundary

The repository does not yet include a production HTTP client, persistent index, crawl scheduler, or automatic seed discovery. No live crawl runs as part of API startup or CI. A future network adapter must enforce the same destination checks at connection time, disable automatic redirects, revalidate every redirect if redirect support is ever approved, and bind the validated DNS result to the actual connection to prevent DNS rebinding between validation and connect.

## Robots and crawl budgets

The pipeline requires an injected robots-policy callback. A production adapter must retrieve and cache each origin's robots.txt using the declared crawler user-agent, fail closed when policy cannot be established, and apply per-origin request delays, concurrency ceilings, retry budgets, and crawl limits. User-submitted URLs are untrusted input, not blanket permission to crawl an entire host.

## Indexing contract

The sink receives a SurfaceDocument with source type surface, original URL, canonical URL, title, description, extracted text, and content type. Canonical links are normalised but are not fetched automatically. The sink is responsible for idempotent upserts and preserving provenance.

## Release gates still outstanding

Before enabling live network crawling: implement a DNS-pinned HTTP transport; verify SSRF and redirect protections at the transport boundary; implement robots retrieval/cache and per-origin budgets; add malware/content safety and takedown controls; add durable indexing; run security tests; and review operational isolation. This B2 code is a testable pipeline foundation, not a production crawler.
