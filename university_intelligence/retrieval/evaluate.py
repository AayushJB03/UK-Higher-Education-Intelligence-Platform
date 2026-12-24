"""Run and score the development split against a frozen lexical corpus."""

import argparse
import json
import os
import platform
import re
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from hashlib import sha256
from math import ceil, log2
from pathlib import Path
from statistics import mean
from time import perf_counter
from typing import Literal, Self

from pydantic import Field, model_validator
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from university_intelligence.config import Settings
from university_intelligence.persistence.db import make_engine
from university_intelligence.retrieval.corpus import Corpus, Model
from university_intelligence.retrieval.search import (
    MAX_QUERY_LENGTH,
    index_corpus,
    search,
)

DEPTHS = (1, 3, 5)


class Expected(Model):
    passage_id: str
    value: str


class Question(Model):
    id: str = Field(pattern=r"^[DH][0-9]{2}$")
    group: str
    university: Literal["leeds", "birmingham", "york", "cross"]
    category: str
    query: str = Field(min_length=1, max_length=MAX_QUERY_LENGTH)
    expected: tuple[Expected, ...]
    unresolved: tuple[str, ...]

    @property
    def relevant(self) -> set[str]:
        return {unit.passage_id for unit in self.expected}


class Dataset(Model):
    format: Literal["phase4-questions-v1"]
    split: Literal["development", "held_out"]
    corpus_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    review: str
    questions: tuple[Question, ...]

    @model_validator(mode="after")
    def check_labels(self) -> Self:
        expected_count, prefix = (30, "D") if self.split == "development" else (15, "H")
        if [question.id for question in self.questions] != [
            f"{prefix}{i:02d}" for i in range(1, expected_count + 1)
        ]:
            raise ValueError("unexpected or duplicate question IDs")
        for question in self.questions:
            if len(question.relevant) != len(question.expected):
                raise ValueError(f"duplicate gold passage on {question.id}")
            if not question.expected and not question.unresolved:
                raise ValueError(f"missing label on {question.id}")
        return self

    def check_corpus(self, corpus: Corpus) -> None:
        if self.corpus_id != corpus.id:
            raise ValueError("dataset and corpus hashes differ")
        ids = {item.id for item in corpus.passages}
        for question in self.questions:
            if not question.relevant <= ids:
                raise ValueError(f"gold passage not in corpus for {question.id}")


def score(ranked: Sequence[str], relevant: set[str]) -> dict[str, float]:
    if not relevant:
        raise ValueError("ranking metrics require relevant passages")
    result = {}
    for depth in DEPTHS:
        shortlist = ranked[:depth]
        hits = len(set(shortlist) & relevant)
        result[f"hit@{depth}"] = float(hits > 0)
        result[f"recall@{depth}"] = hits / len(relevant)
        result[f"precision@{depth}"] = hits / depth
        result[f"complete@{depth}"] = float(hits == len(relevant))
    result["mrr@5"] = next(
        (
            1 / rank
            for rank, identifier in enumerate(ranked[:5], 1)
            if identifier in relevant
        ),
        0.0,
    )
    dcg = sum(
        1 / log2(rank + 1)
        for rank, identifier in enumerate(ranked[:5], 1)
        if identifier in relevant
    )
    ideal = sum(1 / log2(rank + 1) for rank in range(1, min(len(relevant), 5) + 1))
    result["ndcg@5"] = dcg / ideal
    return result


def summary(
    questions: Sequence[Question], hits: dict[str, list[str]]
) -> dict[str, object]:
    scored = [
        score(hits[item.id], item.relevant) for item in questions if item.relevant
    ]
    return {
        "questions": len(questions),
        "scored": len(scored),
        "unanswerable": sum(not item.expected for item in questions),
        "partial": sum(bool(item.expected and item.unresolved) for item in questions),
        "no_results": sum(not hits[item.id] for item in questions),
        "unanswerable_with_results": sum(
            not item.expected and bool(hits[item.id]) for item in questions
        ),
        "metrics": {
            metric: round(mean(row[metric] for row in scored), 6)
            for metric in scored[0]
        }
        if scored
        else {},
    }


def percentile(samples: list[float], fraction: float) -> float:
    return sorted(samples)[ceil(fraction * len(samples)) - 1]


def evaluate(
    engine: Engine,
    corpus: Corpus,
    dataset: Dataset,
    *,
    commit: str,
    repeats: int,
) -> dict[str, object]:
    if dataset.split != "development":
        raise ValueError("Phase 4 evaluation accepts the development split only")
    if repeats < 1:
        raise ValueError("at least one timed repeat is required")
    dataset.check_corpus(corpus)
    started_at = datetime.now(UTC)
    start = perf_counter()
    inserted = index_corpus(engine, corpus)
    indexing_ms = (perf_counter() - start) * 1000
    times: list[float] = []
    ranked: dict[str, list[str]] = {}
    with engine.connect() as connection:
        postgres = connection.execute(text("SELECT version()")).scalar_one()
        index_bytes = connection.execute(
            text("SELECT pg_relation_size('ix_lexical_passage_search_vector')")
        ).scalar_one()
        for question in dataset.questions:
            ranked[question.id] = [
                str(row["passage_id"])
                for row in search(connection, corpus.id, question.query)
            ]
        for _ in range(repeats):
            for question in dataset.questions:
                start = perf_counter()
                rows = search(connection, corpus.id, question.query)
                times.append((perf_counter() - start) * 1000)
                if [str(row["passage_id"]) for row in rows] != ranked[question.id]:
                    raise RuntimeError(f"unstable rank order for {question.id}")

    return {
        "experiment": "phase4-fts-development-v1",
        "hypothesis": (
            "Unfiltered cover-density ranking retrieves explicitly named facts "
            "more reliably than paraphrased or multi-passage questions."
        ),
        "code_commit": commit,
        "development_sha256": sha256(
            dataset.model_dump_json().encode("utf-8")
        ).hexdigest(),
        "corpus_id": corpus.id,
        "started_at": started_at.isoformat(),
        "environment": {
            "runner": platform.platform(),
            "cpu": platform.processor(),
            "logical_cpus": os.cpu_count(),
            "python": platform.python_version(),
            "postgres": postgres,
        },
        "configuration": {
            "algorithm": "PostgreSQL ts_rank_cd",
            "lexical_configuration": "pg_catalog.english",
            "query": "OR across distinct stemmed query lexemes",
            "heading_weight": "A",
            "body_weight": "B",
            "rank_normalization": 0,
            "filters": None,
            "top_k": 5,
            "warmup_passes": 1,
            "timed_repeats": repeats,
        },
        "index": {
            "passages": len(corpus.passages),
            "gin_bytes": index_bytes,
            "load_ms": round(indexing_ms, 3) if inserted else None,
            "created": inserted,
        },
        "latency_ms": {
            "samples": len(times),
            "p50": round(percentile(times, 0.50), 3),
            "p95": round(percentile(times, 0.95), 3),
        },
        "overall": summary(dataset.questions, ranked),
        "by_category": {
            category: summary(
                [item for item in dataset.questions if item.category == category],
                ranked,
            )
            for category in sorted({item.category for item in dataset.questions})
        },
        "by_university": {
            university: summary(
                [item for item in dataset.questions if item.university == university],
                ranked,
            )
            for university in sorted({item.university for item in dataset.questions})
        },
        "ranked_ids": ranked,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("development", type=Path)
    parser.add_argument("--commit", required=True, help="Git commit of the baseline")
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}", args.commit):
        parser.error("--commit requires the full lowercase SHA")
    engine = None
    try:
        corpus = Corpus.model_validate_json(args.corpus.read_bytes())
        dataset = Dataset.model_validate_json(args.development.read_bytes())
        engine = make_engine(Settings())
        result = evaluate(
            engine,
            corpus,
            dataset,
            commit=args.commit,
            repeats=args.repeats,
        )
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return 0
    except (OSError, SQLAlchemyError, ValueError, RuntimeError) as exc:
        print(
            f"Evaluation failed ({type(exc).__name__}). Check inputs and migrations.",
            file=sys.stderr,
        )
    finally:
        if engine is not None:
            engine.dispose()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
