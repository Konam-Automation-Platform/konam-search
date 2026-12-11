"""Bounded discovery of explicitly registered public catalogues and feeds.

This module discovers candidate URLs; it does not crawl candidate pages.
Fetch, DNS/SSRF checks, robots policy, and durable indexing remain adapters.
"""
from __future__ import annotations

import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlsplit
from xml.etree import ElementTree

from .surface import CrawlRejected, normalize_url

MAX_CATALOGUE_BYTES = 2_000_000
MAX_CANDIDATES = 500
ALLOWED_CATALOGUE_TYPES = {
    "application/xml", "text/xml", "application/rss+xml",
    "application/atom+xml", "application/json", "application/feed+json",
}


class DiscoveryRejected(ValueError):
    """A public catalogue or one of its entries violates discovery policy."""


@dataclass(frozen=True)
class PublicCatalogue:
    catalogue_url: str
    publisher: str
    kind: Literal["sitemap", "rss", "atom", "json_catalogue"]
    enabled: bool = True


@dataclass(frozen=True)
class CatalogueResponse:
    status_code: int
    content_type: str
    body: bytes
    final_url: str
    redirected: bool = False


@dataclass(frozen=True)
class DiscoveredURL:
    url: str
    title: str = ""
    description: str = ""
    content_type: str = ""
    published_at: str | None = None
    publisher: str = ""
    discovered_from: str = ""
    discovery_method: str = ""


class PublicCatalogueFetcher:
    """Adapter contract: bounded GET, no redirects, robots-compliant, no cookies."""

    async def fetch(self, url: str, *, max_bytes: int) -> CatalogueResponse:
        raise NotImplementedError


URLValidator = Callable[[str], Awaitable[str]]


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _text(element: ElementTree.Element | None) -> str:
    return "" if element is None else " ".join("".join(element.itertext()).split())


def _xml_entries(body: bytes, kind: str) -> list[dict[str, str]]:
    if re.search(br"<!\\s*(DOCTYPE|ENTITY)", body, flags=re.IGNORECASE):
        raise DiscoveryRejected("DTD and entity declarations are not accepted.")
    try:
        root = ElementTree.fromstring(body)
    except ElementTree.ParseError as exc:
        raise DiscoveryRejected("Catalogue XML is malformed.") from exc
    root_kind = _local_name(root.tag)
    expected = {
        "sitemap": {"urlset", "sitemapindex"},
        "rss": {"rss", "rdf"},
        "atom": {"feed"},
    }
    if root_kind not in expected[kind]:
        raise DiscoveryRejected("XML document does not match the declared catalogue type.")

    entries: list[dict[str, str]] = []
    if kind == "sitemap":
        for node in root:
            node_kind = _local_name(node.tag)
            if node_kind not in {"url", "sitemap"}:
                continue
            fields = {_local_name(child.tag): _text(child) for child in node}
            if fields.get("loc"):
                entries.append({
                    "url": fields["loc"],
                    "published_at": fields.get("lastmod", ""),
                    "entry_kind": node_kind,
                })
    elif kind == "rss":
        for node in root.iter():
            if _local_name(node.tag) != "item":
                continue
            fields = {_local_name(child.tag): _text(child) for child in node}
            if fields.get("link"):
                entries.append({
                    "url": fields["link"], "title": fields.get("title", ""),
                    "description": fields.get("description", ""),
                    "published_at": fields.get("pubdate", ""),
                })
    else:
        for node in root:
            if _local_name(node.tag) != "entry":
                continue
            fields = {_local_name(child.tag): _text(child) for child in node}
            link = next((child.attrib.get("href", "") for child in node
                         if _local_name(child.tag) == "link"
                         and child.attrib.get("rel", "alternate") == "alternate"), "")
            if link:
                entries.append({
                    "url": link, "title": fields.get("title", ""),
                    "description": fields.get("summary", fields.get("content", "")),
                    "published_at": fields.get("updated", fields.get("published", "")),
                })
    return entries


def _json_entries(body: bytes) -> list[dict[str, str]]:
    try:
        payload = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DiscoveryRejected("JSON catalogue is malformed.") from exc
    items = payload.get("items", []) if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        raise DiscoveryRejected("JSON catalogue must contain an items array.")
    entries: list[dict[str, str]] = []
    for item in items[:MAX_CANDIDATES]:
        if isinstance(item, str):
            entries.append({"url": item})
        elif isinstance(item, dict) and isinstance(item.get("url"), str):
            entries.append({
                "url": item["url"], "title": str(item.get("title", ""))[:300],
                "description": str(item.get("description", ""))[:500],
                "content_type": str(item.get("content_type", ""))[:100],
                "published_at": str(item.get("published_at", ""))[:80],
            })
    return entries


class PublicDeepDiscovery:
    """Discover bounded URL candidates from pre-approved public catalogues."""

    def __init__(
        self, fetcher: PublicCatalogueFetcher, validate_url: URLValidator, *,
        max_bytes: int = MAX_CATALOGUE_BYTES, max_candidates: int = MAX_CANDIDATES,
    ) -> None:
        if not 1 <= max_bytes <= MAX_CATALOGUE_BYTES:
            raise ValueError("max_bytes must be between 1 and 2,000,000.")
        if not 1 <= max_candidates <= MAX_CANDIDATES:
            raise ValueError("max_candidates must be between 1 and 500.")
        self.fetcher = fetcher
        self.validate_url = validate_url
        self.max_bytes = max_bytes
        self.max_candidates = max_candidates

    async def discover(self, catalogue: PublicCatalogue) -> list[DiscoveredURL]:
        if not catalogue.enabled:
            raise DiscoveryRejected("Catalogue is disabled.")
        try:
            catalogue_url = await self.validate_url(catalogue.catalogue_url)
        except (CrawlRejected, ValueError) as exc:
            raise DiscoveryRejected(
                "Catalogue URL failed public destination checks."
            ) from exc
        response = await self.fetcher.fetch(catalogue_url, max_bytes=self.max_bytes)
        if response.redirected or normalize_url(response.final_url) != catalogue_url:
            raise DiscoveryRejected("Catalogue redirects are not accepted.")
        if response.status_code != 200:
            raise DiscoveryRejected("Only HTTP 200 catalogues are eligible.")
        if len(response.body) > self.max_bytes:
            raise DiscoveryRejected("Catalogue exceeds the configured byte limit.")
        content_type = response.content_type.split(";", 1)[0].strip().lower()
        if content_type not in ALLOWED_CATALOGUE_TYPES:
            raise DiscoveryRejected("Catalogue content type is not supported.")

        if catalogue.kind == "json_catalogue":
            if content_type not in {"application/json", "application/feed+json"}:
                raise DiscoveryRejected("Declared JSON catalogue has a non-JSON content type.")
            entries = _json_entries(response.body)
        else:
            if content_type not in {
                "application/xml", "text/xml", "application/rss+xml", "application/atom+xml"
            }:
                raise DiscoveryRejected("Declared XML feed has a non-XML content type.")
            entries = _xml_entries(response.body, catalogue.kind)

        results: list[DiscoveredURL] = []
        seen: set[str] = set()
        for entry in entries:
            if len(results) >= self.max_candidates:
                break
            raw_url = entry.get("url", "").strip()
            if not raw_url:
                continue
            try:
                candidate = await self.validate_url(raw_url)
                candidate = normalize_url(candidate)
            except (CrawlRejected, ValueError):
                continue
            if urlsplit(candidate).scheme not in {"http", "https"} or candidate in seen:
                continue
            seen.add(candidate)
            results.append(DiscoveredURL(
                url=candidate, title=entry.get("title", "")[:300],
                description=entry.get("description", "")[:500],
                content_type=entry.get("content_type", "")[:100],
                published_at=entry.get("published_at") or None,
                publisher=catalogue.publisher[:200],
                discovered_from=catalogue_url, discovery_method=catalogue.kind,
            ))
        return results
