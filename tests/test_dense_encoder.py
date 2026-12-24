import os
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest

from university_intelligence.retrieval.encoder import (
    BGEEncoder,
    normalized_cls,
    verified_file,
)


def test_cls_pooling_normalises_per_row() -> None:
    hidden = np.zeros((2, 2, 384), dtype=np.float32)
    hidden[0, 0, :2] = [3, 4]
    hidden[1, 0, 2] = -2
    hidden[:, 1, :] = 99
    actual = normalized_cls(hidden)
    assert actual[0][:3] == pytest.approx([0.6, 0.8, 0])
    assert actual[1][:3] == pytest.approx([0, 0, -1])
    assert np.linalg.norm(actual, axis=1) == pytest.approx([1, 1])
    with pytest.raises(ValueError):
        normalized_cls(np.zeros((1, 1, 384), dtype=np.float32))


def test_artifact_checksum_is_required(tmp_path: Path) -> None:
    path = tmp_path / "artifact"
    path.write_bytes(b"fixture")
    assert verified_file(path, sha256(b"fixture").hexdigest()) == path
    with pytest.raises(ValueError, match="checksum"):
        verified_file(path, sha256(b"different").hexdigest())


def test_real_bge_cpu_forward_pass() -> None:
    directory = os.environ.get("UKHE_BGE_TEST_DIR")
    if directory is None:
        pytest.skip("requires the pinned local BGE artifacts")
    encoder = BGEEncoder(Path(directory))
    query = encoder.query("York MSc Artificial Intelligence tuition fee")
    (passage,) = encoder.passages(
        ["University of York Artificial Intelligence MSc tuition"]
    )
    assert len(query) == len(passage) == 384
    assert np.linalg.norm(query) == pytest.approx(1, abs=1e-5)
    assert np.linalg.norm(passage) == pytest.approx(1, abs=1e-5)
    assert np.dot(query, passage) > 0.5
