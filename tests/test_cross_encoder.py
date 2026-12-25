import os
from math import isfinite
from pathlib import Path

import pytest


def test_real_minilm_scores_query_passage_pairs() -> None:
    directory = os.environ.get("UKHE_MINILM_TEST_DIR")
    if directory is None:
        pytest.skip("requires the pinned local MiniLM artifacts")
    from university_intelligence.retrieval.cross_encoder import MiniLMReranker

    scorer = MiniLMReranker(Path(directory))
    query = "What does the University of York charge for AI MSc tuition?"
    relevant = "York Artificial Intelligence MSc tuition. GBP 33,900 per year."
    unrelated = "Some Leeds programmes close earlier than the advertised deadline."
    scores = scorer.score(query, [unrelated] * 8 + [relevant])
    assert len(scores) == 9 and all(map(isfinite, scores))
    assert scores[-1] > scores[0]
    assert scorer.score(query, []) == []
