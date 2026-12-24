from collections.abc import Callable

import httpx
import pytest

from university_intelligence.ingestion.fetch import Attempt, Fetcher, IngestionError
from university_intelligence.ingestion.registry import USER_AGENT, load_registry


class FakeClock:
    now = 0.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def fake_fetcher(
    handler: Callable[[httpx.Request], httpx.Response], clock: FakeClock
) -> Fetcher:
    client = httpx.Client(
        transport=httpx.MockTransport(handler),
        headers={"User-Agent": USER_AGENT},
        follow_redirects=False,
    )
    return Fetcher(client, check_host=lambda _: None, clock=clock, sleep=clock.sleep)


def test_robots_retry_and_conditional_fetch() -> None:
    clock = FakeClock()
    calls: list[tuple[str, float]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.url.path, clock.now))
        assert request.headers["user-agent"] == USER_AGENT
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nCrawl-delay: 4\n")
        assert request.headers["if-none-match"] == '"v1"'
        if len(calls) == 2:
            return httpx.Response(429, headers={"Retry-After": "6"})
        return httpx.Response(304)

    fetcher = fake_fetcher(handler, clock)
    source = load_registry()["Y01"]
    attempts: list[Attempt] = []
    with fetcher.client:
        result = fetcher.fetch(source, {"If-None-Match": '"v1"'}, attempts)
    assert result.status == 304
    assert calls == [
        ("/robots.txt", 0),
        (httpx.URL(source.fetch_url).path, 4),
        (httpx.URL(source.fetch_url).path, 10),
    ]
    assert [attempt.status for attempt in attempts] == [200, 429, 304]


@pytest.mark.parametrize(
    ("status", "robots", "expected"),
    [
        (200, "User-agent: *\nDisallow: /study/*courses/", "robots_disallowed"),
        (403, "", "robots_unavailable"),
        (302, "", "robots_unavailable"),
    ],
)
def test_unapproved_robots_never_fetches_page(
    status: int, robots: str, expected: str
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/robots.txt"
        return httpx.Response(status, text=robots)

    fetcher = fake_fetcher(handler, FakeClock())
    with fetcher.client, pytest.raises(IngestionError) as error:
        fetcher.fetch(load_registry()["Y01"], {}, [])
    assert error.value.code == expected


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (
            httpx.Response(302, headers={"Location": "http://127.0.0.1/"}),
            "unexpected_redirect",
        ),
        (httpx.Response(200, json={"message": "try later"}), "wrong_content_type"),
        (
            httpx.Response(
                200,
                content=b"x" * (2 * 1024 * 1024 + 1),
                headers={"Content-Type": "text/html"},
            ),
            "response_too_large",
        ),
    ],
)
def test_reject_unexpected_page_response(
    response: httpx.Response, expected: str
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return response

    fetcher = fake_fetcher(handler, FakeClock())
    with fetcher.client, pytest.raises(IngestionError) as error:
        fetcher.fetch(load_registry()["L08"], {}, [])
    assert error.value.code == expected


def test_long_retry_after_defers_remaining_origin_requests() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(429, headers={"Retry-After": "3600"})

    registry = load_registry()
    fetcher = fake_fetcher(handler, FakeClock())
    with fetcher.client:
        for identifier in ["Y01", "Y02"]:
            with pytest.raises(IngestionError, match="later crawl"):
                fetcher.fetch(registry[identifier], {}, [])
    assert len(seen) == 2
