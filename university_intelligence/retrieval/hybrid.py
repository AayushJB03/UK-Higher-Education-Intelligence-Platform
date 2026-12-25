"""Combine lexical and dense passage rankings with reciprocal rank fusion."""

from collections.abc import Sequence

from sqlalchemy import Connection

from university_intelligence.retrieval.dense import search_vector
from university_intelligence.retrieval.scope import PassageScope
from university_intelligence.retrieval.search import MAX_RESULTS, search

RRF_CONSTANT = 60
DEFAULT_CANDIDATE_DEPTH = 10


def fuse(
    lexical: Sequence[dict[str, object]], dense: Sequence[dict[str, object]]
) -> list[dict[str, object]]:
    scores: dict[str, float] = {}
    passages: dict[str, dict[str, object]] = {}
    for ranking in (lexical, dense):
        seen: set[str] = set()
        for rank, passage in enumerate(ranking, 1):
            identifier = str(passage["passage_id"])
            if identifier in seen:
                continue
            seen.add(identifier)
            passages.setdefault(identifier, passage)
            scores[identifier] = scores.get(identifier, 0.0) + 1 / (RRF_CONSTANT + rank)
    return [
        {**passages[identifier], "score": scores[identifier]}
        for identifier in sorted(
            scores, key=lambda identifier: (-scores[identifier], identifier)
        )
    ]


def search_hybrid(
    connection: Connection,
    corpus_id: str,
    encoder_id: str,
    query: str,
    vector: Sequence[float] | None,
    *,
    candidate_depth: int = DEFAULT_CANDIDATE_DEPTH,
    limit: int = 5,
    university: str | None = None,
    entry_year: int | None = None,
    scope: PassageScope | None = None,
) -> list[dict[str, object]]:
    if not 1 <= limit <= candidate_depth <= MAX_RESULTS:
        raise ValueError(f"require 1 <= limit <= candidate depth <= {MAX_RESULTS}")
    if vector is None:
        return []
    lexical = search(
        connection,
        corpus_id,
        query,
        limit=candidate_depth,
        university=university,
        entry_year=entry_year,
        scope=scope,
    )
    dense = search_vector(
        connection,
        corpus_id,
        encoder_id,
        vector,
        limit=candidate_depth,
        university=university,
        entry_year=entry_year,
        scope=scope,
    )
    return fuse(lexical, dense)[:limit]
