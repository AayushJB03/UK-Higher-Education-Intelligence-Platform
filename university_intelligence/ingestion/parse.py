"""HTML cleaning and template-aware evidence locators."""

import unicodedata
from dataclasses import asdict, dataclass
from hashlib import sha256
from json import dumps
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from university_intelligence.ingestion.fetch import IngestionError
from university_intelligence.ingestion.registry import Source

PARSER_VERSION = "html-v1"
BLOCK_TAGS = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "dt", "dd", "table"]


@dataclass(frozen=True)
class Link:
    text: str
    url: str


@dataclass(frozen=True)
class Cell:
    text: str
    header: bool
    colspan: str
    rowspan: str


@dataclass(frozen=True)
class Row:
    locator: str
    cells: tuple[Cell, ...]


@dataclass(frozen=True)
class Block:
    kind: str
    locator: str
    text: str
    rows: tuple[Row, ...]


@dataclass(frozen=True)
class ParsedPage:
    title: str
    text: str
    blocks: tuple[Block, ...]
    links: tuple[Link, ...]
    raw_sha256: str
    content_sha256: str


def clean_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).split())


def parse_html(
    source: Source, body: bytes, *, encoding: str | None = None
) -> ParsedPage:
    soup = BeautifulSoup(body, "html.parser", from_encoding=encoding)
    site_title = soup.find("title")
    page_heading = soup.find("h1")
    title = ""
    for candidate in (page_heading, site_title):
        if candidate is not None:
            title = clean_text(candidate.get_text(" "))
            if title:
                break

    main = soup.select_one(source.selector)
    if main is None or not title:
        raise IngestionError(
            "template_mismatch", "Expected page title and content region"
        )
    selectors = (
        "script, style, template, noscript, svg, nav, footer, .breadcrumbs, .breadcrumb"
    )
    if source.selector == "body":
        selectors += ", header"
    for tag in main.select(selectors):
        if tag.parent is not None:
            tag.decompose()

    text = clean_text(main.get_text(" "))
    if not text:
        raise IngestionError("empty_content", "Registered content region is empty")
    blocks: list[Block] = []
    for tag in main.find_all(BLOCK_TAGS):
        if tag.find_parent(["table", "li", "p", "dt", "dd"]) is not None:
            continue
        locator = f"{source.selector} {tag.name} [block {len(blocks) + 1}]"
        rows: list[Row] = []
        if tag.name == "table":
            for row in tag.find_all("tr"):
                if row.find_parent("table") is not tag:
                    continue
                cells = row.find_all(["td", "th"], recursive=False)
                rows.append(
                    Row(
                        f"{locator} [row {len(rows) + 1}]",
                        tuple(
                            Cell(
                                clean_text(cell.get_text(" ")),
                                cell.name == "th",
                                str(cell.get("colspan", "1")),
                                str(cell.get("rowspan", "1")),
                            )
                            for cell in cells
                        ),
                    )
                )
        blocks.append(
            Block(tag.name, locator, clean_text(tag.get_text(" ")), tuple(rows))
        )

    links = []
    for anchor in main.find_all("a", href=True):
        try:
            url = urljoin(source.fetch_url, str(anchor["href"]))
            parts = urlsplit(url)
        except ValueError:
            continue
        if parts.scheme in {"https", "http"} and parts.hostname and not parts.username:
            links.append(Link(clean_text(anchor.get_text(" ")), url))

    # Fingerprint the normalized content, including table structure and links.
    normalized = dumps(
        {
            "title": title,
            "text": text,
            "blocks": [asdict(block) for block in blocks],
            "links": [asdict(link) for link in links],
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return ParsedPage(
        title,
        text,
        tuple(blocks),
        tuple(links),
        sha256(body).hexdigest(),
        sha256(normalized.encode("utf-8")).hexdigest(),
    )
