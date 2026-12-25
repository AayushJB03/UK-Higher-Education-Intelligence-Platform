from collections.abc import Sequence
from dataclasses import dataclass

import pytest

from university_intelligence.retrieval.rerank import rerank

CANDIDATES: list[dict[str, object]] = [
    {"passage_id": "b", "heading": "B", "body": "Beta", "score": 2.0},
    {"passage_id": "a", "heading": "A", "body": "Alpha", "score": 1.0},
    {"passage_id": "c", "heading": "C", "body": "Gamma", "provenance": {"source": "Y"}},
]


@dataclass
class FixtureScorer:
    scores: Sequence[float]

    def score(self, query: str, passages: Sequence[str]) -> Sequence[float]:
        assert query == "Question"
        assert list(passages) == ["B\nBeta", "A\nAlpha", "C\nGamma"]
        return self.scores


def test_rerank_keeps_candidate_identity_provenance_and_tie_order() -> None:
    result = rerank(FixtureScorer((0.5, 0.5, 1.1)), "Question", CANDIDATES)
    assert [row["passage_id"] for row in result] == ["c", "b", "a"]
    assert result[0]["provenance"] == {"source": "Y"}
    assert [row["score"] for row in result] == [1.1, 0.5, 0.5]
    assert CANDIDATES[0]["score"] == 2.0
    assert rerank(FixtureScorer(()), "Question", []) == []


@pytest.mark.parametrize("scores", [(0.1,), (0.1, 0.2, float("nan"))])
def test_rerank_rejects_misaligned_or_nonfinite_scores(
    scores: tuple[float, ...],
) -> None:
    with pytest.raises(ValueError, match="one finite score per candidate"):
        rerank(FixtureScorer(scores), "Question", CANDIDATES)
