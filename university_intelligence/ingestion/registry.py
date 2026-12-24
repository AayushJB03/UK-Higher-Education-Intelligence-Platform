"""The reviewed source inventory and its exact official origins."""

from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

USER_AGENT_TOKEN = "UKHEIntelligence"
USER_AGENT = (
    "UKHEIntelligence/0.1 "
    "(+https://github.com/AayushJB03/UK-Higher-Education-Intelligence-Platform)"
)

University = Literal["leeds", "birmingham", "york"]

OFFICIAL_HOSTS: dict[str, University] = {
    "www.leeds.ac.uk": "leeds",
    "courses.leeds.ac.uk": "leeds",
    "catalogue.leeds.ac.uk": "leeds",
    "www.birmingham.ac.uk": "birmingham",
    "www.york.ac.uk": "york",
}
SOURCE_PREFIX: dict[University, str] = {"leeds": "L", "birmingham": "B", "york": "Y"}


def official_host(url: str) -> str:
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.netloc not in OFFICIAL_HOSTS
        or not parts.path.startswith("/")
        or parts.fragment
        or any(character.isspace() or character == "\\" for character in url)
    ):
        raise ValueError("expected an HTTPS URL on an exact registered origin")
    return parts.netloc


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[LBY][0-9]{2}$")
    kind: Literal[
        "programme",
        "application",
        "country",
        "english",
        "fees",
        "modules",
        "scholarship",
    ]
    fetch_url: str
    selector: str = Field(min_length=1)
    canonical_url: str | None = None

    @property
    def host(self) -> str:
        return official_host(self.fetch_url)

    @property
    def university(self) -> University:
        return OFFICIAL_HOSTS[self.host]

    @property
    def citation_url(self) -> str:
        return self.canonical_url or self.fetch_url

    @model_validator(mode="after")
    def validate_origin(self) -> Self:
        if not self.id.startswith(SOURCE_PREFIX[self.university]):
            raise ValueError("source ID does not match its university")
        if official_host(self.citation_url) != self.host:
            raise ValueError("canonical URL must stay on the fetch origin")
        return self


def load_registry() -> dict[str, Source]:
    data = Path(__file__).with_name("sources.json").read_bytes()
    sources = TypeAdapter(list[Source]).validate_json(data)
    registry = {source.id: source for source in sources}
    if len(registry) != len(sources):
        raise ValueError("duplicate source IDs")
    if len({source.fetch_url for source in sources}) != len(sources):
        raise ValueError("duplicate fetch URLs")
    return registry
