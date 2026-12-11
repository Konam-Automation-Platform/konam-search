# 0003 — Registered public catalogue discovery

- Status: Accepted for B3.
- Decision: discover URLs only from explicitly enabled public catalogues in supported sitemap, RSS, Atom, and JSON formats.
- Decision: separate discovery candidates from fetched/indexed documents; discovery never implies indexing.
- Security: catalogue and candidate URLs require independent public-destination validation; catalogue fetch adapters must be bounded, redirect-free, credential-free, robots-compliant, and DNS-pinned.
- Consequence: this module is testable with fixtures and adapters without outbound network access or persistent infrastructure. The Surface crawler remains responsible for candidate page crawl policy.
