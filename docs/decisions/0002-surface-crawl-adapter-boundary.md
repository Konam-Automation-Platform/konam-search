# 0002 — Surface crawler adapter boundary

- Status: Accepted for B2.
- Decision: keep DNS resolution, HTTP retrieval, robots policy, and document indexing behind injected interfaces.
- Rationale: the first implementation can be tested without outbound network access, paid infrastructure, or persistent storage. It also lets independent crawler/index workstreams implement adapters against stable contracts.
- Security requirement: production HTTP transport must pin the validated public DNS address to the connection and must not automatically follow redirects. A preflight DNS lookup alone is insufficient to prevent DNS rebinding.
- Consequence: the B2 pipeline is not enabled as a live crawler and does not change the Search API's source status until a production adapter and release gates are completed.
