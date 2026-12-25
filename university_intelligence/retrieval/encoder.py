"""Pinned BGE Small encoder using a one-thread CPU ONNX session."""

from collections.abc import Sequence
from hashlib import file_digest
from pathlib import Path
from typing import cast

import numpy as np
import onnxruntime as ort
from numpy.typing import NDArray
from tokenizers import Tokenizer

from university_intelligence.persistence.schema import EMBEDDING_DIMENSIONS

MODEL = "BAAI/bge-small-en-v1.5"
REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"
MODEL_SHA256 = "828e1496d7fabb79cfa4dcd84fa38625c0d3d21da474a00f08db0f559940cf35"
TOKENIZER_SHA256 = "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
MAX_TOKENS = 512
BATCH_SIZE = 8
INPUTS = {"input_ids", "attention_mask", "token_type_ids"}


def verified_file(path: Path, expected: str) -> Path:
    with path.open("rb") as file:
        if file_digest(file, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected checksum for {path.name}")
    return path


def cpu_session(weights: Path) -> ort.InferenceSession:
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    return ort.InferenceSession(
        str(weights), sess_options=options, providers=["CPUExecutionProvider"]
    )


def normalized_cls(hidden: NDArray[np.float32]) -> list[list[float]]:
    if (
        hidden.ndim != 3
        or not hidden.shape[1]
        or hidden.shape[2] != EMBEDDING_DIMENSIONS
    ):
        raise ValueError("unexpected BGE output shape")
    cls = hidden[:, 0, :]
    norms = np.linalg.norm(cls, axis=1, keepdims=True)
    if not np.all(np.isfinite(norms) & (norms > 0)):
        raise ValueError("BGE emitted a nonfinite or zero embedding")
    return cast(list[list[float]], (cls / norms).tolist())


class BGEEncoder:
    id = f"{MODEL}@{REVISION}:fp32-cls-l2-query-prefix-v1"

    def __init__(self, directory: Path) -> None:
        weights = verified_file(directory / "model.onnx", MODEL_SHA256)
        tokenizer = verified_file(directory / "tokenizer.json", TOKENIZER_SHA256)
        self.tokenizer = Tokenizer.from_file(str(tokenizer))
        self.tokenizer.enable_truncation(max_length=MAX_TOKENS)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        self.session = cpu_session(weights)
        self.inputs = {entry.name for entry in self.session.get_inputs()}
        if not {"input_ids", "attention_mask"} <= self.inputs <= INPUTS:
            raise ValueError("unexpected BGE ONNX inputs")
        if "last_hidden_state" not in {
            entry.name for entry in self.session.get_outputs()
        }:
            raise ValueError("expected BGE last_hidden_state output")

    def encode(self, values: Sequence[str]) -> list[list[float]]:
        result: list[list[float]] = []
        for offset in range(0, len(values), BATCH_SIZE):
            batch = self.tokenizer.encode_batch(
                list(values[offset : offset + BATCH_SIZE])
            )
            available = {
                "input_ids": [entry.ids for entry in batch],
                "attention_mask": [entry.attention_mask for entry in batch],
                "token_type_ids": [entry.type_ids for entry in batch],
            }
            inputs = {
                key: np.asarray(available[key], dtype=np.int64) for key in self.inputs
            }
            output = self.session.run(["last_hidden_state"], inputs)
            result.extend(normalized_cls(cast(NDArray[np.float32], output[0])))
        return result

    def passages(self, values: Sequence[str]) -> list[list[float]]:
        return self.encode(values)

    def query(self, value: str) -> list[float]:
        return self.encode([QUERY_PREFIX + value])[0]
