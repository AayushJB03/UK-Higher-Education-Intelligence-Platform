"""Typed facts with source-relative evidence references."""

from datetime import date
from decimal import Decimal
from hashlib import sha256
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Audience = Literal["home", "international", "international_incl_eu", "home_or_online"]


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class MoneyValue(FrozenModel):
    kind: Literal["tuition_fee", "application_fee"]
    amount_minor: Annotated[int, Field(ge=0)]
    currency: Literal["GBP"] = "GBP"
    basis: Literal["annual", "total", "per_application"]
    study_mode: Literal["full_time"] | None = None
    explicit_waiver: bool = False

    @model_validator(mode="after")
    def validate_basis(self) -> "MoneyValue":
        if self.explicit_waiver and self.amount_minor != 0:
            raise ValueError("A fee waiver must be zero")
        if self.kind == "tuition_fee" and self.basis == "per_application":
            raise ValueError("A tuition fee must be annual or total")
        if self.kind == "application_fee" and self.basis != "per_application":
            raise ValueError("An application fee must be scoped per application")
        return self


class EnglishValue(FrozenModel):
    kind: Literal["english_requirement"] = "english_requirement"
    test: Literal["IELTS"] = "IELTS"
    overall: Annotated[Decimal, Field(ge=0, le=9)]
    minimum_component: Annotated[Decimal, Field(ge=0, le=9)]

    @model_validator(mode="after")
    def validate_component(self) -> "EnglishValue":
        if self.minimum_component > self.overall:
            raise ValueError(
                "An IELTS component threshold cannot exceed the overall score"
            )
        return self


class DeadlineValue(FrozenModel):
    kind: Literal["application_deadline"] = "application_deadline"
    date: date
    earlier_course_deadlines_possible: bool = False
    excludes_online: bool = False


class Evidence(FrozenModel):
    locator: Annotated[str, Field(min_length=1, max_length=500)]
    excerpt_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Fact(FrozenModel):
    programme_key: Annotated[str, Field(min_length=1, max_length=96)] | None = None
    entry_year: Annotated[int, Field(ge=2000, le=2100)] | None = None
    audience: Audience | None = None
    value: MoneyValue | EnglishValue | DeadlineValue
    evidence: Annotated[tuple[Evidence, ...], Field(min_length=1)]

    @property
    def key(self) -> str:
        # A source batch cannot assert two values for the same field and scope.
        fields = (self.value.kind, self.programme_key, self.entry_year, self.audience)
        return sha256(repr(fields).encode("utf-8")).hexdigest()
