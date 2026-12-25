import pytest

from university_intelligence.retrieval.hybrid import fuse


def test_fusion_uses_ranks_and_preserves_provenance() -> None:
    lexical: list[dict[str, object]] = [
        {"passage_id": "b", "score": 200, "provenance": {"source_id": "B01"}},
        {"passage_id": "a", "score": 0.1},
        {"passage_id": "b", "score": 0.01},
    ]
    dense: list[dict[str, object]] = [
        {"passage_id": "c", "score": 1.0},
        {"passage_id": "b", "score": -0.2},
    ]

    hits = fuse(lexical, dense)
    assert [hit["passage_id"] for hit in hits] == ["b", "c", "a"]
    assert hits[0]["score"] == pytest.approx(1 / 61 + 1 / 62)
    assert hits[0]["provenance"] == {"source_id": "B01"}
    assert lexical[0]["score"] == 200


def test_fusion_breaks_ties_by_id_and_accepts_empty_rankings() -> None:
    lexical: list[dict[str, object]] = [{"passage_id": "b"}, {"passage_id": "a"}]
    dense: list[dict[str, object]] = list(reversed(lexical))

    assert [hit["passage_id"] for hit in fuse(lexical, dense)] == ["a", "b"]
    assert [hit["passage_id"] for hit in fuse([], dense)] == ["a", "b"]
    assert fuse([], []) == []
