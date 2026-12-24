"""Conservative scoped extraction from the reviewed source templates."""

import re
from collections.abc import Callable, Sequence
from datetime import date, datetime
from decimal import Decimal
from hashlib import sha256

from bs4 import BeautifulSoup

from university_intelligence.ingestion.fetch import IngestionError
from university_intelligence.ingestion.parse import Block, ParsedPage, clean_text
from university_intelligence.ingestion.registry import Source
from university_intelligence.persistence.facts import (
    Audience,
    DeadlineValue,
    EnglishValue,
    Evidence,
    Fact,
    MoneyValue,
)

EXTRACTOR_VERSION = "rules-v1"
PROGRAMMES = {
    "L01": "leeds-advanced-computer-science-ai",
    "L02": "leeds-computer-science-with-ai",
    "B01": "birmingham-ai-machine-learning",
    "B02": "birmingham-ai",
}
YORK_TITLES = {
    "Artificial Intelligence (MSc)": "york-ai",
    "Artificial Intelligence with Large Language Models (MSc)": "york-ai-llm",
}
PROGRAMME_TITLES = {
    "L01": "Advanced Computer Science (Artificial Intelligence) MSc",
    "L02": "Computer Science with Artificial Intelligence MSc",
    "B01": "Artificial Intelligence (AI) and Machine Learning MSc",
    "B02": "Artificial Intelligence (AI) MSc",
}
AMOUNT = r"£(\d{1,3}(?:,\d{3})+|\d+)(\.\d{2})?"
DATE = r"([0-9]{1,2} [A-Za-z]+ 20[0-9]{2})"
IELTS = re.compile(
    r"(?:For this course we require )?IELTS ([0-9](?:\.[05])?)(?: overall)?,? "
    r"with no less than ([0-9](?:\.[05])?) in any (?:component|band)(?:[.:,]|$)",
    re.IGNORECASE,
)


def require[T](items: Sequence[T], label: str) -> T:
    if len(items) != 1:
        raise IngestionError(
            "ambiguous_evidence", f"Expected one {label}; found {len(items)}"
        )
    return items[0]


def excerpt(locator: str, text: str) -> Evidence:
    return Evidence(
        locator=locator, excerpt_sha256=sha256(text.encode("utf-8")).hexdigest()
    )


def evidence(block: Block) -> Evidence:
    return excerpt(block.locator, block.text)


def block_with(
    blocks: Sequence[Block], predicate: Callable[[str], bool], label: str
) -> Block:
    return require([block for block in blocks if predicate(block.text)], label)


def matching_block(
    blocks: Sequence[Block], pattern: re.Pattern[str], label: str
) -> Block:
    return block_with(blocks, lambda text: bool(pattern.fullmatch(text)), label)


def tuition(text: str, basis: str) -> MoneyValue:
    suffix = {
        "total": r" \(Total\)",
        "annual": r"(?: \(full-time\))?",
    }[basis]
    match = re.fullmatch(AMOUNT + suffix, text, re.IGNORECASE)
    if match is None:
        raise IngestionError("unsupported_amount", "Expected a labeled GBP amount")
    pounds, decimal = match.groups()
    minor = int(pounds.replace(",", "")) * 100 + int((decimal or ".00")[1:])
    return MoneyValue(
        kind="tuition_fee",
        amount_minor=minor,
        basis="total" if basis == "total" else "annual",
        study_mode="full_time" if basis == "annual" else None,
    )


def english(text: str) -> EnglishValue:
    match = IELTS.match(text)
    if match is None:
        raise IngestionError(
            "unsupported_ielts", "Could not confirm the IELTS thresholds"
        )
    return EnglishValue(overall=Decimal(match[1]), minimum_component=Decimal(match[2]))


def entry_year(academic_year: str) -> int:
    start, end = academic_year.split("/")
    year = int(start)
    if end != f"{(year + 1) % 100:02d}":
        raise IngestionError(
            "invalid_entry_year", "Academic-year endpoints are inconsistent"
        )
    return year


def calendar_date(string: str) -> date:
    try:
        return datetime.strptime(string, "%d %B %Y").date()
    except ValueError as exc:
        raise IngestionError(
            "invalid_deadline", "Expected a valid day, month and year"
        ) from exc


def leeds_key_fact(soup: BeautifulSoup, label: str) -> tuple[str, Evidence]:
    selector = "dl.uol-key-facts__list"
    terms = soup.select(f"{selector} dt")
    term = require(
        [
            (i, tag)
            for i, tag in enumerate(terms, 1)
            if clean_text(tag.get_text(" ")) == label
        ],
        label,
    )
    index, tag = term
    definition = tag.find_next_sibling()
    if definition is None or definition.name != "dd":
        raise IngestionError("missing_definition", f"Missing value for {label}")
    text = clean_text(definition.get_text(" "))
    return text, excerpt(f"{selector} [term {index}: {label}]", f"{label}: {text}")


def leeds(source: Source, soup: BeautifulSoup, page: ParsedPage) -> list[Fact]:
    start, start_evidence = leeds_key_fact(soup, "Start date")
    start_match = re.fullmatch(r"September (20[0-9]{2})", start)
    if start_match is None:
        raise IngestionError(
            "missing_entry_year", "Expected a single September start date"
        )
    year = int(start_match[1])
    programme = PROGRAMMES[source.id]
    delivery, delivery_evidence = leeds_key_fact(soup, "Delivery type")
    if delivery.casefold() != "on campus":
        raise IngestionError("unexpected_delivery", "Expected the campus programme")
    uk, uk_evidence = leeds_key_fact(soup, "UK fees")
    overseas, overseas_evidence = leeds_key_fact(soup, "International fees")
    language, language_evidence = leeds_key_fact(soup, "English language requirements")
    facts = [
        Fact(
            programme_key=programme,
            entry_year=year,
            audience="home",
            value=tuition(uk, "total"),
            evidence=(uk_evidence, start_evidence, delivery_evidence),
        ),
        Fact(
            programme_key=programme,
            entry_year=year,
            audience="international",
            value=tuition(overseas, "total"),
            evidence=(overseas_evidence, start_evidence, delivery_evidence),
        ),
        Fact(
            programme_key=programme,
            entry_year=year,
            value=english(language),
            evidence=(language_evidence, start_evidence, delivery_evidence),
        ),
    ]
    if source.id == "L01":
        audiences: tuple[tuple[Audience, str], ...] = (
            ("international", "International"),
            ("home", "UK"),
        )
        for audience, label in audiences:
            pattern = re.compile(
                DATE + rf"\s*[-–—]\s*{label} applicants", re.IGNORECASE
            )
            block = matching_block(page.blocks, pattern, label)
            match = require(pattern.findall(block.text), f"{label} deadline")
            day = calendar_date(match)
            if day.year != year:
                raise IngestionError(
                    "deadline_year_mismatch", "Deadline year conflicts with intake"
                )
            facts.append(
                Fact(
                    programme_key=programme,
                    entry_year=year,
                    audience=audience,
                    value=DeadlineValue(date=day),
                    evidence=(evidence(block), start_evidence, delivery_evidence),
                )
            )
    return facts


def birmingham(source: Source, soup: BeautifulSoup, page: ParsedPage) -> list[Fact]:
    if source.id == "B03":
        waiver = block_with(
            page.blocks,
            lambda text: (
                text.casefold()
                == "no, there are no application fees for postgraduate taught courses "
                "at the university of birmingham."
            ),
            "explicit application fee waiver",
        )
        return [
            Fact(
                value=MoneyValue(
                    kind="application_fee",
                    amount_minor=0,
                    basis="per_application",
                    explicit_waiver=True,
                ),
                evidence=(evidence(waiver),),
            )
        ]

    fee_prefix = "Fees (international) "
    tile_selector = ".course-tile__top"
    tiles = [clean_text(tag.get_text(" ")) for tag in soup.select(tile_selector)]
    fee_tile = require(
        [text for text in tiles if text.startswith(fee_prefix)],
        "international fee tile",
    )
    source_amount = fee_tile.removeprefix(fee_prefix)
    if not source_amount.casefold().endswith(" (full-time)"):
        raise IngestionError("missing_study_mode", "Expected a labeled full-time fee")
    amount = block_with(
        page.blocks, lambda text: text == source_amount, "published fee amount"
    )
    fee_pattern = re.compile(
        r"We charge an annual tuition fee\. Fees for (20[0-9]{2}) entry are above\."
    )
    billing = block_with(
        page.blocks,
        lambda text: bool(fee_pattern.fullmatch(text)),
        "tuition year and basis",
    )
    if page.blocks.index(billing) != page.blocks.index(amount) + 1:
        raise IngestionError(
            "ambiguous_fee_scope", "Fee amount and year label are no longer adjacent"
        )
    year = int(require(fee_pattern.findall(billing.text), "fee entry year"))
    language = block_with(
        page.blocks, lambda text: bool(IELTS.match(text)), "course IELTS rule"
    )
    programme = PROGRAMMES[source.id]
    return [
        Fact(
            programme_key=programme,
            entry_year=year,
            audience="international",
            value=tuition(source_amount, "annual"),
            evidence=(
                excerpt(f"{tile_selector} [international]", fee_tile),
                evidence(amount),
                evidence(billing),
            ),
        ),
        Fact(
            programme_key=programme,
            value=english(language.text),
            evidence=(evidence(language),),
        ),
    ]


def york_fees(page: ParsedPage) -> list[Fact]:
    pattern = re.compile(
        r"International \(including EU\) tuition fee rates (20[0-9]{2}/[0-9]{2}) entry"
    )
    scope = block_with(
        page.blocks, lambda text: bool(pattern.fullmatch(text)), "York fee scope"
    )
    year = entry_year(require(pattern.findall(scope.text), "York fee entry year"))
    basis = block_with(
        page.blocks,
        lambda text: (
            text == "You'll need to pay an annual tuition fee "
            "for your postgraduate taught course."
        ),
        "annual fee basis",
    )
    results = []
    for title, programme in YORK_TITLES.items():
        label = require([block for block in page.blocks if block.text == title], title)
        index = page.blocks.index(label) + 1
        if index >= len(page.blocks):
            raise IngestionError("missing_fee", "York course is missing a fee row")
        row = page.blocks[index]
        prefix = "Full-time (1 year): "
        if row.kind != "li" or not row.text.startswith(prefix):
            raise IngestionError(
                "missing_fee", "York course is missing its full-time fee row"
            )
        results.append(
            Fact(
                programme_key=programme,
                entry_year=year,
                audience="international_incl_eu",
                value=tuition(row.text.removeprefix(prefix), "annual"),
                evidence=(
                    evidence(scope),
                    evidence(basis),
                    evidence(label),
                    evidence(row),
                ),
            )
        )
    return results


def york_deadlines(page: ParsedPage) -> list[Fact]:
    scope_pattern = re.compile(
        r"Applications to study a postgraduate taught course at York in "
        r"(20[0-9]{2}/[0-9]{2}) close on:"
    )
    scope = block_with(
        page.blocks,
        lambda text: bool(scope_pattern.fullmatch(text)),
        "York deadline intake",
    )
    year = entry_year(require(scope_pattern.findall(scope.text), "York deadline year"))
    exception = block_with(
        page.blocks,
        lambda text: text.startswith(
            "However, some courses may have earlier closing dates."
        ),
        "course-specific exception",
    )
    results = []
    audiences: tuple[tuple[Audience, str], ...] = (
        (
            "international",
            r" for international applications \(excluding online courses\)",
        ),
        ("home_or_online", r" for home applications and all online courses\.?"),
    )
    for audience, suffix in audiences:
        pattern = re.compile(DATE + suffix)
        block = matching_block(page.blocks, pattern, audience)
        day = calendar_date(
            require(pattern.findall(block.text), "York application deadline")
        )
        if day.year != year:
            raise IngestionError(
                "deadline_year_mismatch", "Deadline year conflicts with intake"
            )
        results.append(
            Fact(
                entry_year=year,
                audience=audience,
                value=DeadlineValue(
                    date=day,
                    earlier_course_deadlines_possible=True,
                    excludes_online=audience == "international",
                ),
                evidence=(evidence(scope), evidence(block), evidence(exception)),
            )
        )
    return results


EXTRACTABLE = {*PROGRAMMES, "B03", "Y03", "Y04"}


def extract(source: Source, page: ParsedPage, body: bytes) -> tuple[Fact, ...]:
    title = PROGRAMME_TITLES.get(source.id)
    if title is not None and page.title.casefold() != title.casefold():
        raise IngestionError(
            "programme_mismatch", "Page title differs from the registered programme"
        )
    if source.id in {"L01", "L02", "B01", "B02", "B03"}:
        soup = BeautifulSoup(body, "html.parser")
        facts = (
            leeds(source, soup, page)
            if source.university == "leeds"
            else birmingham(source, soup, page)
        )
    elif source.id == "Y03":
        facts = york_fees(page)
    elif source.id == "Y04":
        facts = york_deadlines(page)
    else:
        raise IngestionError(
            "unsupported_source", "No reviewed extraction rule for this source"
        )
    if not facts or len({fact.key for fact in facts}) != len(facts):
        raise IngestionError(
            "invalid_fact_set", "Fact set is empty or contains overlapping scope"
        )
    return tuple(facts)
