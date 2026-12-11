import pytest

from konam_search.deep_public import (
    CatalogueResponse,
    DiscoveryRejected,
    PublicCatalogue,
    PublicDeepDiscovery,
)


class Fetcher:
    def __init__(self, response):
        self.response = response

    async def fetch(self, url, *, max_bytes):
        return self.response


async def validate_public(url):
    if "private" in url:
        raise ValueError("private destination")
    return url


@pytest.mark.asyncio
async def test_discovers_sitemap_entries_and_preserves_provenance():
    response = CatalogueResponse(
        200, "application/xml",
        b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        b"<url><loc>https://public.example/a</loc><lastmod>2026-01-01</lastmod></url>"
        b"<url><loc>https://public.example/b</loc></url></urlset>",
        "https://catalogue.example/sitemap.xml",
    )
    discovery = PublicDeepDiscovery(Fetcher(response), validate_public)
    found = await discovery.discover(PublicCatalogue(
        "https://catalogue.example/sitemap.xml", "Example Publisher", "sitemap"
    ))
    assert [item.url for item in found] == [
        "https://public.example/a", "https://public.example/b"
    ]
    assert found[0].publisher == "Example Publisher"
    assert found[0].discovered_from.endswith("sitemap.xml")
    assert found[0].published_at == "2026-01-01"


@pytest.mark.asyncio
async def test_discovers_public_json_catalogue():
    response = CatalogueResponse(
        200, "application/json",
        b'{"items":[{"url":"https://data.example/dataset","title":"Open dataset"}]}',
        "https://catalogue.example/open.json",
    )
    discovery = PublicDeepDiscovery(Fetcher(response), validate_public)
    found = await discovery.discover(PublicCatalogue(
        "https://catalogue.example/open.json", "Open Data", "json_catalogue"
    ))
    assert found[0].title == "Open dataset"


@pytest.mark.asyncio
async def test_rejects_disabled_catalogue_and_redirect():
    discovery = PublicDeepDiscovery(
        Fetcher(CatalogueResponse(200, "application/xml", b"<urlset/>",
                                 "https://elsewhere.example/")),
        validate_public,
    )
    with pytest.raises(DiscoveryRejected, match="disabled"):
        await discovery.discover(PublicCatalogue(
            "https://catalogue.example/sitemap.xml", "Publisher", "sitemap", False
        ))
    with pytest.raises(DiscoveryRejected, match="redirects"):
        await discovery.discover(PublicCatalogue(
            "https://catalogue.example/sitemap.xml", "Publisher", "sitemap"
        ))


@pytest.mark.asyncio
async def test_rejects_xml_dtd_and_entity_declarations():
    response = CatalogueResponse(
        200, "application/xml",
        b'<!DOCTYPE urlset [<!ENTITY x "https://evil.example">]><urlset/>',
        "https://catalogue.example/sitemap.xml",
    )
    discovery = PublicDeepDiscovery(Fetcher(response), validate_public)
    with pytest.raises(DiscoveryRejected, match="DTD"):
        await discovery.discover(PublicCatalogue(
            "https://catalogue.example/sitemap.xml", "Publisher", "sitemap"
        ))


@pytest.mark.asyncio
async def test_skips_private_and_duplicate_candidates():
    response = CatalogueResponse(
        200, "application/json",
        b'{"items":["https://public.example/a","https://private.example/x",'
        b'"https://public.example/a"]}',
        "https://catalogue.example/list.json",
    )
    discovery = PublicDeepDiscovery(Fetcher(response), validate_public)
    found = await discovery.discover(PublicCatalogue(
        "https://catalogue.example/list.json", "Publisher", "json_catalogue"
    ))
    assert [item.url for item in found] == ["https://public.example/a"]


@pytest.mark.asyncio
async def test_enforces_catalogue_size_limit():
    response = CatalogueResponse(
        200, "application/json", b'{"items":[]}',
        "https://catalogue.example/list.json",
    )
    discovery = PublicDeepDiscovery(Fetcher(response), validate_public, max_bytes=5)
    with pytest.raises(DiscoveryRejected, match="byte limit"):
        await discovery.discover(PublicCatalogue(
            "https://catalogue.example/list.json", "Publisher", "json_catalogue"
        ))
