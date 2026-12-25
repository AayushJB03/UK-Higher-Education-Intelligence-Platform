"""Rescore a bounded candidate list while preserving evidence provenance."""

from collections.abc import Sequence
from math import isfinite
from typing import Protocol


class PairScorer(Protocol):
    def score(self, query: str, passages: Sequence[str]) -> Sequence[float]: ...


def rerank(
    scorer: PairScorer, query: str, candidates: Sequence[dict[str, object]]
) -> list[dict[str, object]]:
    if not candidates:
        return []
    scores = scorer.score(
        query, [f"{row['heading']}\n{row['body']}" for row in candidates]
    )
    if len(scores) != len(candidates) or not all(map(isfinite, scores)):
        raise ValueError("reranker must return one finite score per candidate")
    scored = sorted(zip(scores, candidates, strict=True), key=lambda pair: -pair[0])
    return [{**row, "score": score} for score, row in scored]
