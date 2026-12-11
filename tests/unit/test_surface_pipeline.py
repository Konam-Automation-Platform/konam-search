import pytest

from konam_search.surface import (
    CrawlRejected,
    FetchResponse,
    SurfaceCrawlPipeline,
    extract_document,
    normalize_url,
    validate_public_destination,
)


class Resolver:
    def __init__(self, addresses):
        self.addresses = addresses

    async def resolve(self, hostname, port):
        return self.addresses


class Fetcher:
    def __init__(self, response):
        self.response = response
        self.calls = []

    async def fetch(self, url, *, user_agent, max_bytes):
        self.calls.append((url, user_agent, max_bytes))
        return self.response


class Sink:
    def __init__(self):
        self.documents = []

    async def upsert(self, document):
        self.documents.append(document)


async def allow(_):
    return True


async def deny(_):
    return False


def test_normalizes_safe_http_url():
    assert normalize_url("HTTPS://Example.COM/a//b#fragment") == "https://example.com/a/b"


@pytest.mark.parametrize("url", [
    "file:///etc/passwd", "http://127.0.0.1/admin", "http://192.168.1.10/",
    "http://localhost/", "http://user:pass@example.org/", "http://example.org:8080/",
])
def test_rejects_unsafe_url_forms(url):
    with pytest.raises(CrawlRejected):
        normalize_url(url)


@pytest.mark.asyncio
async def test_rejects_dns_rebinding_private_destination():
    with pytest.raises(CrawlRejected, match="non-public"):
        await validate_public_destination(
            "https://example.org", Resolver(["93.184.216.34", "10.0.0.8"])
        )


@pytest.mark.asyncio
async def test_rejects_all_private_dns_results():
    with pytest.raises(CrawlRejected):
        await validate_public_destination("https://example.org", Resolver(["127.0.0.1"]))


def test_extracts_text_and_ignores_script_content():
    document = extract_document(
        "https://example.org/",
        b"<html><head><title>Example</title><script>secret()</script>"
        b'<meta name="description" content="A description"></head>'
        b"<body><h1>Hello</h1><p>Public page</p></body></html>",
    )
    assert document.title == "Example"
    assert document.description == "A description"
    assert "Hello Public page" in document.text
    assert "secret" not in document.text


@pytest.mark.asyncio
async def test_pipeline_indexes_eligible_page():
    response = FetchResponse(
        200, "text/html; charset=utf-8", b"<title>Example</title><p>Public content</p>",
        "https://example.org/",
    )
    fetcher, sink = Fetcher(response), Sink()
    pipeline = SurfaceCrawlPipeline(
        fetcher, sink, resolver=Resolver(["93.184.216.34"]), robots_allowed=allow,
    )
    document = await pipeline.crawl_one("https://example.org/")
    assert document.title == "Example"
    assert len(sink.documents) == 1
    assert fetcher.calls[0][2] <= 1_000_000


@pytest.mark.asyncio
async def test_pipeline_rejects_robots_denial_before_fetch():
    fetcher = Fetcher(None)
    pipeline = SurfaceCrawlPipeline(
        fetcher, Sink(), resolver=Resolver(["93.184.216.34"]), robots_allowed=deny,
    )
    with pytest.raises(CrawlRejected, match="Robots"):
        await pipeline.crawl_one("https://example.org/")
    assert fetcher.calls == []


@pytest.mark.asyncio
async def test_pipeline_rejects_redirects_and_non_html():
    redirected = FetchResponse(
        200, "text/html", b"<p>text</p>", "https://other.example/", redirected=True,
    )
    pipeline = SurfaceCrawlPipeline(
        Fetcher(redirected), Sink(), resolver=Resolver(["93.184.216.34"]),
        robots_allowed=allow,
    )
    with pytest.raises(CrawlRejected, match="Redirects"):
        await pipeline.crawl_one("https://example.org/")
