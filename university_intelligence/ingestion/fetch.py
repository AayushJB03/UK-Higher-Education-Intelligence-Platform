"""Bounded HTTP retrieval for the exact reviewed source URLs."""

import socket
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from ipaddress import ip_address
from math import isfinite
from typing import Literal

import httpx
from protego import Protego

from university_intelligence.ingestion.registry import USER_AGENT_TOKEN, Source

MAX_HTML_BYTES = 2 * 1024 * 1024
MAX_ROBOTS_BYTES = 512 * 1024
MAX_ATTEMPTS = 3
MAX_RETRY_WAIT = 15.0
RETRY_STATUSES = {408, 429, 500, 502, 503, 504}


class IngestionError(Exception):
    """A safe failure code and explanation for logs and operators."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Attempt:
    target: Literal["robots", "page"]
    status: int | None
    outcome: str


@dataclass(frozen=True)
class Download:
    status: int
    headers: httpx.Headers
    body: bytes = b""


def require_public_host(host: str) -> None:
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise IngestionError(
            "dns_failed", "Official host could not be resolved"
        ) from exc
    if not addresses or any(
        not ip_address(address[4][0]).is_global for address in addresses
    ):
        raise IngestionError(
            "non_public_host", "Official host resolved to a non-public address"
        )


def retry_delay(value: str | None) -> float:
    if value is None:
        return 0
    if value.isascii() and value.isdecimal():
        return float(value)
    try:
        moment = parsedate_to_datetime(value)
    except (ValueError, OverflowError):
        return 0
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return max(0, (moment - datetime.now(UTC)).total_seconds())


class Fetcher:
    def __init__(
        self,
        client: httpx.Client,
        *,
        check_host: Callable[[str], None] = require_public_host,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.client = client
        self.check_host = check_host
        self.clock = clock
        self.sleep = sleep
        self.policies: dict[str, Protego] = {}
        self.denied_origins: dict[str, IngestionError] = {}
        self.last_request: dict[str, float] = {}
        self.delay: dict[str, float] = {}

    def fetch(
        self, source: Source, headers: dict[str, str], attempts: list[Attempt]
    ) -> Download:
        host = source.host
        if host in self.denied_origins:
            raise self.denied_origins[host]
        if host not in self.policies:
            try:
                self.policies[host] = self.read_robots(host, attempts)
            except IngestionError as exc:
                self.denied_origins[host] = exc
                raise
        if not self.policies[host].can_fetch(source.fetch_url, USER_AGENT_TOKEN):
            raise IngestionError(
                "robots_disallowed", "robots.txt disallows the source URL"
            )

        result = self.request(host, source.fetch_url, "page", headers, attempts)
        if result.status == 200:
            return result
        if result.status == 304 and headers:
            return result
        if 300 <= result.status < 400:
            raise IngestionError(
                "unexpected_redirect",
                "Unexpected redirect or validator response. Review the registered URL.",
            )
        raise IngestionError("http_status", f"Source returned HTTP {result.status}")

    def read_robots(self, host: str, attempts: list[Attempt]) -> Protego:
        self.check_host(host)
        result = self.request(
            host, f"https://{host}/robots.txt", "robots", {}, attempts
        )
        if result.status in (404, 410):
            return Protego.parse("")
        if result.status != 200:
            raise IngestionError(
                "robots_unavailable", f"robots.txt returned HTTP {result.status}"
            )
        try:
            policy = Protego.parse(result.body.decode("utf-8-sig"))
        except (ValueError, UnicodeError) as exc:
            raise IngestionError(
                "robots_invalid", "robots.txt could not be decoded"
            ) from exc

        delay = policy.crawl_delay(USER_AGENT_TOKEN) or 0
        rate = policy.request_rate(USER_AGENT_TOKEN)
        if rate is not None:
            if (
                rate.start_time is not None
                or rate.end_time is not None
                or rate.requests < 1
            ):
                raise IngestionError(
                    "robots_schedule", "Robots rate schedule needs manual review"
                )
            delay = max(delay, rate.seconds / rate.requests)
        if policy.visit_time(USER_AGENT_TOKEN) is not None:
            raise IngestionError(
                "robots_schedule", "Robots visit-time needs manual review"
            )
        if not isfinite(delay) or delay > MAX_RETRY_WAIT:
            raise IngestionError(
                "robots_delay", "Robots crawl delay exceeds the run budget"
            )
        self.delay[host] = max(2, delay)
        return policy

    def request(
        self,
        host: str,
        url: str,
        target: Literal["robots", "page"],
        headers: dict[str, str],
        attempts: list[Attempt],
    ) -> Download:
        for retry in range(MAX_ATTEMPTS):
            if host in self.last_request:
                wait = self.last_request[host] + self.delay.get(host, 2) - self.clock()
                if wait > 0:
                    self.sleep(wait)
            self.last_request[host] = self.clock()
            status = None
            delay = 0.0
            try:
                with self.client.stream("GET", url, headers=headers) as response:
                    status = response.status_code
                    if status not in RETRY_STATUSES:
                        result = self.read_response(response, target)
                        attempts.append(Attempt(target, status, "response"))
                        return result
                    delay = retry_delay(response.headers.get("retry-after"))
                    attempts.append(Attempt(target, status, "retryable_status"))
            except IngestionError as exc:
                attempts.append(Attempt(target, status, exc.code))
                raise
            except httpx.RequestError as exc:
                attempts.append(Attempt(target, status, type(exc).__name__))

            if delay > MAX_RETRY_WAIT or (status == 429 and retry == MAX_ATTEMPTS - 1):
                error = IngestionError("rate_limited", "Server requested a later crawl")
                self.denied_origins[host] = error
                raise error
            if retry < MAX_ATTEMPTS - 1 or delay:
                self.sleep(max(2**retry if retry < MAX_ATTEMPTS - 1 else 0, delay))

        raise IngestionError("retry_exhausted", f"Retry budget exhausted for {target}")

    def read_response(
        self, response: httpx.Response, target: Literal["robots", "page"]
    ) -> Download:
        if response.status_code != 200:
            return Download(response.status_code, response.headers)

        content_type = (
            response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        )
        allowed = (
            {"text/plain"}
            if target == "robots"
            else {"text/html", "application/xhtml+xml"}
        )
        if content_type not in allowed:
            raise IngestionError(
                "wrong_content_type", f"Unexpected {target} media type"
            )

        limit = MAX_ROBOTS_BYTES if target == "robots" else MAX_HTML_BYTES
        body = bytearray()
        deadline = self.last_request[response.url.host] + 30
        for chunk in response.iter_bytes():
            if self.clock() > deadline:
                raise IngestionError(
                    "response_timeout", f"{target.capitalize()} response timed out"
                )
            if len(body) + len(chunk) > limit:
                raise IngestionError(
                    "response_too_large", f"{target.capitalize()} exceeds byte limit"
                )
            body.extend(chunk)
        return Download(response.status_code, response.headers, bytes(body))
