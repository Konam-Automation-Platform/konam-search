"""Policy-first surface-web discovery primitives.

Network fetching and indexing are injected adapters. The default repository
foundation deliberately does not start network crawls or persist documents.
"""
from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import ClassVar, Protocol
from urllib.parse import urlsplit, urlunsplit

MAX_BODY_BYTES = 1_000_000
ALLOWED_CONTENT_TYPES = {"text/html", "application/xhtml+xml"}
USER_AGENT = "KonamSearchBot/0.1 (+https://github.com/Konam-Automation-Platform/konam-search)"


class CrawlRejected(ValueError):
    """Raised when a URL or response violates crawl policy."""


class DNSResolver(Protocol):
    async def resolve(self, hostname: str, port: int) -> list[str]: ...


class PageFetcher(Protocol):
    async def fetch(self, url: str, *, user_agent: str, max_bytes: int) -> FetchResponse: ...


class DocumentSink(Protocol):
    async def upsert(self, document: SurfaceDocument) -> None: ...


@dataclass(frozen=True)
class FetchResponse:
    status_code: int
    content_type: str
    body: bytes
    final_url: str
    redirected: bool = False


@dataclass(frozen=True)
class SurfaceDocument:
    url: str
    canonical_url: str
    title: str
    description: str
    text: str
    content_type: str = "text/html"
    source_type: str = "surface"


class SystemDNSResolver:
    async def resolve(self, hostname: str, port: int) -> list[str]:
        loop = asyncio.get_running_loop()
        records = await loop.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        return list({record[4][0] for record in records})


def normalize_url(value: str) -> str:
    """Normalise a public HTTP(S) URL without following or fetching it."""
    try:
        parts = urlsplit(value.strip())
        scheme = parts.scheme.lower()
        hostname = parts.hostname
        port = parts.port
    except ValueError as exc:
        raise CrawlRejected("Malformed URL.") from exc
    if scheme not in {"http", "https"} or not hostname:
        raise CrawlRejected("Only absolute HTTP and HTTPS URLs are eligible.")
    if parts.username is not None or parts.password is not None:
        raise CrawlRejected("URLs containing credentials are not eligible.")
    if port is not None and port not in ({80} if scheme == "http" else {443}):
        raise CrawlRejected("Non-standard ports are not eligible.")
    host = hostname.encode("idna").decode("ascii").lower().rstrip(".")
    if not host or host == "localhost" or host.endswith(".localhost"):
        raise CrawlRejected("Local hostnames are not eligible.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        raise CrawlRejected("Non-public IP destinations are not eligible.")
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc = f"{netloc}:{port}"
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    return urlunsplit((scheme, netloc, path, parts.query, ""))


async def validate_public_destination(url: str, resolver: DNSResolver | None = None) -> str:
    """Resolve and reject private, local, reserved, or mixed DNS destinations."""
    normalized = normalize_url(url)
    host = urlsplit(normalized).hostname
    assert host is not None
    try:
        ipaddress.ip_address(host)
        return normalized
    except ValueError:
        pass
    dns = resolver or SystemDNSResolver()
    try:
        addresses = await dns.resolve(host, 443 if normalized.startswith("https:") else 80)
    except (OSError, socket.gaierror) as exc:
        raise CrawlRejected("Destination could not be safely resolved.") from exc
    if not addresses:
        raise CrawlRejected("Destination has no usable public address.")
    for value in addresses:
        try:
            address = ipaddress.ip_address(value)
        except ValueError as exc:
            raise CrawlRejected("DNS returned an invalid address.") from exc
        if not address.is_global:
            raise CrawlRejected("DNS destination resolves to a non-public address.")
    return normalized


class _HTMLTextExtractor(HTMLParser):
    BLOCKED: ClassVar[set[str]] = {"script", "style", "noscript", "svg", "template"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.description = ""
        self.canonical = ""
        self.text_parts: list[str] = []
        self._in_title = False
        self._blocked = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): value or "" for key, value in attrs}
        if tag.lower() == "title":
            self._in_title = True
        if tag.lower() in self.BLOCKED:
            self._blocked += 1
        if (
            tag.lower() == "meta"
            and values.get("name", "").lower() == "description"
            and not self.description
        ):
            self.description = values.get("content", "").strip()[:500]
        if tag.lower() == "link" and "canonical" in values.get("rel", "").lower().split():
            self.canonical = values.get("href", "").strip()

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False
        if tag.lower() in self.BLOCKED and self._blocked:
            self._blocked -= 1

    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if not value:
            return
        if self._in_title:
            self.title_parts.append(value)
        if not self._blocked:
            self.text_parts.append(value)


def extract_document(url: str, body: bytes) -> SurfaceDocument:
    try:
        parser = _HTMLTextExtractor()
        parser.feed(body.decode("utf-8", errors="replace"))
        parser.close()
    except Exception as exc:
        raise CrawlRejected("HTML content could not be parsed.") from exc
    title = " ".join(parser.title_parts).strip()[:300] or url
    text = " ".join(parser.text_parts)
    if not text:
        raise CrawlRejected("Page contains no indexable text.")
    canonical = url
    if parser.canonical:
        from urllib.parse import urljoin
        try:
            canonical = normalize_url(urljoin(url, parser.canonical))
        except CrawlRejected:
            canonical = url
    return SurfaceDocument(
        url=url, canonical_url=canonical, title=title,
        description=parser.description, text=text[:100_000],
    )


RobotsCheck = Callable[[str], Awaitable[bool]]


class SurfaceCrawlPipeline:
    """One-page bounded pipeline; scheduling and per-origin budgets live upstream."""

    def __init__(
        self, fetcher: PageFetcher, sink: DocumentSink, *,
        resolver: DNSResolver | None = None, robots_allowed: RobotsCheck,
        max_body_bytes: int = MAX_BODY_BYTES,
    ) -> None:
        if not 1 <= max_body_bytes <= MAX_BODY_BYTES:
            raise ValueError("max_body_bytes must be between 1 and 1,000,000.")
        self.fetcher = fetcher
        self.sink = sink
        self.resolver = resolver
        self.robots_allowed = robots_allowed
        self.max_body_bytes = max_body_bytes

    async def crawl_one(self, url: str) -> SurfaceDocument:
        safe_url = await validate_public_destination(url, self.resolver)
        if not await self.robots_allowed(safe_url):
            raise CrawlRejected("Robots policy disallows this URL.")
        response = await self.fetcher.fetch(
            safe_url, user_agent=USER_AGENT, max_bytes=self.max_body_bytes
        )
        if response.redirected or normalize_url(response.final_url) != safe_url:
            raise CrawlRejected("Redirects are not followed by this pipeline.")
        if response.status_code != 200:
            raise CrawlRejected("Only HTTP 200 responses are indexable.")
        content_type = response.content_type.split(";", 1)[0].strip().lower()
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise CrawlRejected("Response content type is not eligible.")
        if len(response.body) > self.max_body_bytes:
            raise CrawlRejected("Response exceeds the configured byte limit.")
        document = extract_document(safe_url, response.body)
        await self.sink.upsert(document)
        return document
