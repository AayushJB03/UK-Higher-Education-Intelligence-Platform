"""Explicit filters for structured-facts-v1 passage identities."""

from typing import Annotated

from pydantic import Field

from university_intelligence.persistence.facts import Audience
from university_intelligence.retrieval.corpus import Model

ProgrammeTarget = Annotated[
    str, Field(pattern=r"^(leeds|birmingham|york)/[a-z0-9]+(-[a-z0-9]+)*$")
]


class PassageScope(Model):
    programmes: tuple[ProgrammeTarget, ...] = ()
    audiences: tuple[Audience, ...] = ()

    def predicate(self) -> tuple[str, dict[str, list[str]]]:
        """Return a predicate for a passage table aliased as p and its binds."""
        clauses = []
        parameters: dict[str, list[str]] = {}
        if self.programmes:
            clauses.append(
                "(p.university || '/' || split_part(p.passage_id, '/', 2))"
                " = ANY(:scope_programmes)"
            )
            parameters["scope_programmes"] = list(self.programmes)
        if self.audiences:
            clauses.append("split_part(p.passage_id, '/', 4) = ANY(:scope_audiences)")
            parameters["scope_audiences"] = list(self.audiences)
        if clauses:
            clauses.append("cardinality(string_to_array(p.passage_id, '/')) = 5")
        return " AND ".join(clauses), parameters
