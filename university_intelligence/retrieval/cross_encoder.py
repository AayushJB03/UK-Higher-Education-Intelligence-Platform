"""Pinned MS MARCO MiniLM cross-encoder using CPU ONNX Runtime."""

from collections.abc import Sequence
from pathlib import Path
from typing import cast

import numpy as np
from numpy.typing import NDArray
from tokenizers import Tokenizer

from university_intelligence.retrieval.encoder import INPUTS, cpu_session, verified_file

MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"
REVISION = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
MODEL_SHA256 = "5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a"
TOKENIZER_SHA256 = "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"
MAX_TOKENS = 512
BATCH_SIZE = 8


class MiniLMReranker:
    def __init__(self, directory: Path) -> None:
        weights = verified_file(directory / "model.onnx", MODEL_SHA256)
        tokenizer = verified_file(directory / "tokenizer.json", TOKENIZER_SHA256)
        self.tokenizer = Tokenizer.from_file(str(tokenizer))
        self.tokenizer.enable_truncation(
            max_length=MAX_TOKENS, strategy="longest_first"
        )
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        self.session = cpu_session(weights)
        if {entry.name for entry in self.session.get_inputs()} != INPUTS:
            raise ValueError("unexpected MiniLM ONNX inputs")
        if {entry.name for entry in self.session.get_outputs()} != {"logits"}:
            raise ValueError("expected MiniLM logits output")

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        scores: list[float] = []
        for offset in range(0, len(passages), BATCH_SIZE):
            pairs = [(query, value) for value in passages[offset : offset + BATCH_SIZE]]
            batch = self.tokenizer.encode_batch(pairs)
            inputs = {
                "input_ids": np.asarray([entry.ids for entry in batch], dtype=np.int64),
                "attention_mask": np.asarray(
                    [entry.attention_mask for entry in batch], dtype=np.int64
                ),
                "token_type_ids": np.asarray(
                    [entry.type_ids for entry in batch], dtype=np.int64
                ),
            }
            (output,) = self.session.run(["logits"], inputs)
            logits = cast(NDArray[np.float32], output)
            if logits.shape != (len(batch), 1):
                raise ValueError("expected one MiniLM logit per query-passage pair")
            scores.extend(logits[:, 0].tolist())
        return scores
