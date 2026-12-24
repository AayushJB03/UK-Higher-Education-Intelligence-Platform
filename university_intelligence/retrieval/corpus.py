"""Generate reproducible evidence passages from published structured facts."""

from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import Engine

from university_intelligence.ingestion.registry import University
from university_intelligence.persistence.extract import (
    PROGRAMME_TITLES,
    PROGRAMMES,
    YORK_TITLES,
)
from university_intelligence.persistence.facts import (
    Audience,
    DeadlineValue,
    EnglishValue,
    Evidence,
    MoneyValue,
)
from university_intelligence.persistence.repository import current_facts

UNIVERSITIES = {
    "leeds": "University of Leeds",
    "birmingham": "University of Birmingham",
    "york": "University of York",
}
TITLES = {
    **{key: PROGRAMME_TITLES[identifier] for identifier, key in PROGRAMMES.items()},
    **{key: title for title, key in YORK_TITLES.items()},
}
AUDIENCES = {
    "home": "UK home applicants",
    "international": "international applicants",
    "international_incl_eu": "international including EU applicants",
    "home_or_online": "home applicants and online courses",
}
LABELS = {
    "tuition_fee": "tuition fee",
    "application_fee": "application fee",
    "english_requirement": "IELTS English language requirement",
    "application_deadline": "application deadline",
}


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Observation(Model):
    fact_id: int
    university: University
    source_id: str
    mode: Literal["live"]
    observed_at: datetime
    source_version_id: int
    title: str
    fetch_url: str
    citation_url: str
    raw_sha256: str
    content_sha256: str
    parser_version: str
    extractor_version: str
    kind: str
    programme_key: str | None
    entry_year: int | None
    audience: Audience | None
    value: MoneyValue | EnglishValue | DeadlineValue
    verification_status: Literal["extracted"]
    evidence: Annotated[tuple[Evidence, ...], Field(min_length=1)]


class Provenance(Model):
    source_id: str
    title: str
    fetch_url: str
    citation_url: str
    observed_at: datetime
    raw_sha256: str
    content_sha256: str
    parser_version: str
    extractor_version: str
    evidence: Annotated[tuple[Evidence, ...], Field(min_length=1)]


class Passage(Model):
    id: Annotated[str, Field(min_length=1, max_length=160)]
    university: University
    entry_year: int | None = None
    heading: Annotated[str, Field(min_length=1)]
    body: Annotated[str, Field(min_length=1)]
    provenance: Provenance


class Corpus(Model):
    format: Literal["structured-facts-v1"] = "structured-facts-v1"
    passages: Annotated[tuple[Passage, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def validate_order(self) -> Self:
        ids = [item.id for item in self.passages]
        if ids != sorted(set(ids)):
            raise ValueError("passages must have distinct IDs in sorted order")
        return self

    @property
    def id(self) -> str:
        return sha256(self.model_dump_json().encode("utf-8")).hexdigest()


def render_value(value: MoneyValue | EnglishValue | DeadlineValue) -> str:
    if isinstance(value, MoneyValue):
        if value.explicit_waiver:
            return "GBP 0 per application. The application fee is explicitly waived."
        basis = {
            "annual": "per year annual",
            "total": "total",
            "per_application": "per application",
        }[value.basis]
        amount = Decimal(value.amount_minor) / 100
        mode = " Full-time study." if value.study_mode == "full_time" else ""
        return f"GBP {amount:.2f} £{amount:,.2f} {basis}.{mode}"
    if isinstance(value, EnglishValue):
        return (
            f"IELTS overall {value.overall}. "
            f"Minimum component score {value.minimum_component} in each band."
        )
    date = value.date
    details = [f"Closing date {date.isoformat()} ({date.day} {date:%B} {date.year})."]
    if value.earlier_course_deadlines_possible:
        details.append("Some courses can close earlier.")
    if value.excludes_online:
        details.append("Online courses excluded.")
    return " ".join(details)


def build_passage(row: Observation) -> Passage:
    entity = TITLES[row.programme_key] if row.programme_key else "Postgraduate taught"
    audience = AUDIENCES[row.audience] if row.audience else ""
    year = f"Entry year {row.entry_year}." if row.entry_year else ""
    heading = f"{UNIVERSITIES[row.university]} {entity} {LABELS[row.kind]}"
    scope = f"{audience}." if audience else ""
    identity = "/".join(
        (
            row.source_id,
            row.programme_key or "policy",
            str(row.entry_year or "undated"),
            row.audience or "all",
            row.kind,
        )
    )
    return Passage(
        id=identity,
        university=row.university,
        entry_year=row.entry_year,
        heading=heading,
        body=" ".join(filter(None, (scope, year, render_value(row.value)))),
        provenance=Provenance.model_validate(
            {key: getattr(row, key) for key in Provenance.model_fields}
        ),
    )


def freeze(engine: Engine) -> Corpus:
    facts = (Observation.model_validate(row) for row in current_facts(engine))
    return Corpus(
        passages=tuple(sorted(map(build_passage, facts), key=lambda item: item.id))
    )
