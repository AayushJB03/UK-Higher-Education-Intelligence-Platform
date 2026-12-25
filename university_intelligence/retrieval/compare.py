"""Measure one retrieval method per fresh process on the Phase 4 development split."""

import argparse
import json
import os
import platform
import re
import sys
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Literal

import psutil
from pydantic import TypeAdapter
from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import SQLAlchemyError

from university_intelligence.config import Settings
from university_intelligence.persistence.db import make_engine
from university_intelligence.retrieval.corpus import Corpus
from university_intelligence.retrieval.dense import (
    Encoder,
    embed_query,
    index_dense,
    search_vector,
)
from university_intelligence.retrieval.evaluate import Dataset, percentile, summary
from university_intelligence.retrieval.hybrid import (
    DEFAULT_CANDIDATE_DEPTH,
    RRF_CONSTANT,
    search_hybrid,
)
from university_intelligence.retrieval.rerank import PairScorer, rerank
from university_intelligence.retrieval.scope import PassageScope
from university_intelligence.retrieval.search import MAX_RESULTS, index_corpus, search

Method = Literal["fts", "dense", "rrf"]
ScopeMode = Literal["programme", "audience", "both"]
SCOPES = TypeAdapter(dict[str, PassageScope])
TOP_K = 5
STORAGE = """
SELECT pg_relation_size('ix_lexical_passage_search_vector') AS lexical_gin_bytes,
       pg_total_relation_size('lexical_passage') AS lexical_passage_total_bytes,
       pg_total_relation_size('dense_embedding') AS dense_embedding_total_bytes,
       pg_indexes_size('dense_embedding') AS dense_embedding_index_bytes,
       pg_total_relation_size('dense_collection') AS dense_collection_total_bytes,
       pg_indexes_size('dense_collection') AS dense_collection_index_bytes,
       coalesce((SELECT sum(pg_column_size(embedding)) FROM dense_embedding), 0)
           AS vector_column_bytes
"""


def peak_rss_bytes(process: psutil.Process) -> int | None:
    if sys.platform == "win32":
        value = getattr(process.memory_info(), "peak_wset", None)
        return int(value) if value is not None else None
    if sys.platform in {"linux", "darwin"}:
        from resource import RUSAGE_SELF, getrusage

        high_water = getrusage(RUSAGE_SELF).ru_maxrss
        return int(high_water) * (1024 if sys.platform == "linux" else 1)
    return None


def backend_allocations(connection: Connection) -> int:
    return int(
        connection.execute(
            text("SELECT sum(total_bytes) FROM pg_backend_memory_contexts")
        ).scalar_one()
    )


def lookup(
    connection: Connection,
    corpus_id: str,
    query: str,
    encoder: Encoder | None,
    candidate_depth: int | None,
    scope: PassageScope | None,
    reranker: PairScorer | None,
) -> tuple[list[str], float, float, float]:
    start = perf_counter()
    if encoder is None:
        encoded_at = start
        rows = search(connection, corpus_id, query, limit=TOP_K, scope=scope)
    else:
        vector = embed_query(encoder, query)
        encoded_at = perf_counter()
        if candidate_depth is not None:
            rows = search_hybrid(
                connection,
                corpus_id,
                encoder.id,
                query,
                vector,
                candidate_depth=candidate_depth,
                limit=TOP_K,
                scope=scope,
            )
        else:
            rows = (
                search_vector(
                    connection, corpus_id, encoder.id, vector, limit=TOP_K, scope=scope
                )
                if vector is not None
                else []
            )
    retrieved_at = perf_counter()
    if reranker is not None:
        rows = rerank(reranker, query, rows)
    end = perf_counter() if reranker is not None else retrieved_at
    return (
        [str(row["passage_id"]) for row in rows],
        (encoded_at - start) * 1000,
        (retrieved_at - encoded_at) * 1000,
        (end - retrieved_at) * 1000,
    )


def timing(samples: list[float]) -> dict[str, float]:
    return {
        "p50": round(percentile(samples, 0.50), 3),
        "p95": round(percentile(samples, 0.95), 3),
    }


def measure(
    engine: Engine,
    corpus: Corpus,
    dataset: Dataset,
    *,
    method: Method,
    model_dir: Path | None,
    commit: str,
    repeats: int,
    candidate_depth: int | None = None,
    scopes: dict[str, PassageScope] | None = None,
    scope_mode: ScopeMode | None = None,
    reranker_dir: Path | None = None,
) -> dict[str, object]:
    if dataset.split != "development":
        raise ValueError("comparison measures only development questions")
    if repeats < 1 or (method != "fts" and model_dir is None):
        raise ValueError(
            "require positive repeats and a model directory for dense or RRF"
        )
    if method == "rrf":
        if candidate_depth is None:
            candidate_depth = DEFAULT_CANDIDATE_DEPTH
        if not TOP_K <= candidate_depth <= MAX_RESULTS:
            raise ValueError(
                f"require candidate depth between {TOP_K} and {MAX_RESULTS}"
            )
    elif candidate_depth is not None:
        raise ValueError("candidate depth is only configurable for RRF")
    dataset.check_corpus(corpus)
    if (scopes is None) != (scope_mode is None):
        raise ValueError("scoped comparison requires scopes and a scope mode")
    active_scopes: dict[str, PassageScope] = {}
    filters = None
    if scopes is not None:
        if scopes.keys() != {question.id for question in dataset.questions}:
            raise ValueError("scope annotations must cover exactly the development IDs")
        active_scopes = {
            identifier: PassageScope(
                programmes=scope.programmes if scope_mode != "audience" else (),
                audiences=scope.audiences if scope_mode != "programme" else (),
            )
            for identifier, scope in scopes.items()
        }
        filters = {
            "mode": scope_mode,
            "annotations_sha256": sha256(SCOPES.dump_json(scopes)).hexdigest(),
            "programme_questions": sum(
                bool(scope.programmes) for scope in active_scopes.values()
            ),
            "audience_questions": sum(
                bool(scope.audiences) for scope in active_scopes.values()
            ),
        }
    started = datetime.now(UTC)
    process = psutil.Process()
    initial = process.memory_info().rss
    encoder: Encoder | None = None
    model: dict[str, object] = {}
    start = perf_counter()
    if method != "fts" and model_dir is not None:
        import onnxruntime

        from university_intelligence.retrieval.encoder import (
            BATCH_SIZE,
            MAX_TOKENS,
            MODEL,
            MODEL_SHA256,
            QUERY_PREFIX,
            REVISION,
            TOKENIZER_SHA256,
            BGEEncoder,
        )

        encoder = BGEEncoder(model_dir)
        model = {
            "repository": MODEL,
            "revision": REVISION,
            "encoder_id": encoder.id,
            "onnxruntime": onnxruntime.__version__,
            "provider": "CPUExecutionProvider",
            "precision": "float32",
            "pooling": "CLS",
            "normalization": "L2",
            "threads": 1,
            "query_prefix": QUERY_PREFIX,
            "max_tokens": MAX_TOKENS,
            "passage_batch_size": BATCH_SIZE,
            "dimensions": 384,
            "model_sha256": MODEL_SHA256,
            "tokenizer_sha256": TOKENIZER_SHA256,
        }
    model_ms = (perf_counter() - start) * 1000 if encoder is not None else None
    reranker: PairScorer | None = None
    reranker_model: dict[str, object] | None = None
    reranker_ms: float | None = None
    if reranker_dir is not None:
        import onnxruntime

        from university_intelligence.retrieval import cross_encoder

        start = perf_counter()
        reranker = cross_encoder.MiniLMReranker(reranker_dir)
        reranker_ms = round((perf_counter() - start) * 1000, 3)
        reranker_model = {
            "repository": cross_encoder.MODEL,
            "revision": cross_encoder.REVISION,
            "onnxruntime": onnxruntime.__version__,
            "provider": "CPUExecutionProvider",
            "precision": "float32",
            "threads": 1,
            "max_tokens": cross_encoder.MAX_TOKENS,
            "batch_size": cross_encoder.BATCH_SIZE,
            "model_sha256": cross_encoder.MODEL_SHA256,
            "tokenizer_sha256": cross_encoder.TOKENIZER_SHA256,
            "output": "raw relevance logit",
            "input": "query and passage heading plus body",
        }
    after_model = process.memory_info().rss
    start = perf_counter()
    if encoder is None:
        created = index_corpus(engine, corpus)
        build = {
            "created": created,
            "write_ms": round((perf_counter() - start) * 1000, 3),
        }
    else:
        build_result = index_dense(engine, corpus, encoder)
        build = {
            "created": build_result.created,
            "encode_ms": round(build_result.encode_ms, 3),
            "write_ms": round(build_result.write_ms, 3),
        }
    build["total_ms"] = round((perf_counter() - start) * 1000, 3)
    after_index = process.memory_info().rss

    rankings: dict[str, list[str]] = {}
    encoding, retrieval, reranking = [], [], []
    corpus_id = corpus.id
    with engine.connect() as connection:
        postgres = connection.execute(text("SELECT version()")).scalar_one()
        pgvector = connection.execute(
            text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
        ).scalar_one()
        storage = dict(connection.execute(text(STORAGE)).mappings().one())
        before_backend = backend_allocations(connection)
        for question in dataset.questions:
            rankings[question.id] = lookup(
                connection,
                corpus_id,
                question.query,
                encoder,
                candidate_depth,
                active_scopes.get(question.id),
                reranker,
            )[0]
        for _ in range(repeats):
            for question in dataset.questions:
                ids, encode_ms, query_ms, rerank_ms = lookup(
                    connection,
                    corpus_id,
                    question.query,
                    encoder,
                    candidate_depth,
                    active_scopes.get(question.id),
                    reranker,
                )
                if ids != rankings[question.id]:
                    raise RuntimeError(f"unstable ranking on {question.id}")
                encoding.append(encode_ms)
                retrieval.append(query_ms)
                reranking.append(rerank_ms)
        after_backend = backend_allocations(connection)
    fusion_configuration = (
        {"candidate_depth_per_method": candidate_depth, "rrf_constant": RRF_CONSTANT}
        if method == "rrf"
        else {}
    )
    retrieval_stage = (
        "sql_materialization_and_fusion"
        if method == "rrf"
        else "sql_and_materialization"
    )
    experiment = "phase6-rrf-v1" if method == "rrf" else "phase5-dense-vs-fts-v1"
    if filters is not None:
        experiment = "phase6-scope-v1"
    if reranker is not None:
        experiment = "phase6-cross-encoder-v1"
    return {
        "experiment": experiment,
        "method": method,
        "code_commit": commit,
        "started_at": started.isoformat(),
        "corpus_id": corpus_id,
        "passages": len(corpus.passages),
        "development_sha256": sha256(
            dataset.model_dump_json().encode("utf-8")
        ).hexdigest(),
        "model": model,
        "model_load_ms": round(model_ms, 3) if model_ms is not None else None,
        "reranker": reranker_model,
        "reranker_load_ms": reranker_ms,
        "algorithm": {
            "fts": "PostgreSQL ts_rank_cd",
            "dense": "exact pgvector cosine distance",
            "rrf": "reciprocal rank fusion of ts_rank_cd and exact pgvector cosine",
        }[method],
        "configuration": {
            "filters": filters,
            "top_k": TOP_K,
            "warmup_passes": 1,
            "repeats": repeats,
            "reranker_candidate_limit": TOP_K if reranker is not None else None,
            **fusion_configuration,
        },
        "environment": {
            "host": platform.platform(),
            "cpu": platform.processor(),
            "logical_cpus": os.cpu_count(),
            "python": platform.python_version(),
            "postgres": postgres,
            "pgvector": pgvector,
        },
        "storage_bytes": storage,
        "build": build,
        "latency_ms": {
            "samples": len(retrieval),
            "end_to_end": timing(
                [
                    a + b + c
                    for a, b, c in zip(encoding, retrieval, reranking, strict=True)
                ]
            ),
            "embedding": timing(encoding) if encoder is not None else None,
            retrieval_stage: timing(retrieval),
            "reranking": timing(reranking) if reranker is not None else None,
        },
        "memory_bytes": {
            "process_initial_rss": initial,
            "process_post_model_rss": after_model,
            "process_post_index_rss": after_index,
            "process_warm_rss": process.memory_info().rss,
            "process_peak_rss": peak_rss_bytes(process),
            "postgres_backend_contexts_before": before_backend,
            "postgres_backend_contexts_after": after_backend,
        },
        "overall": summary(dataset.questions, rankings),
        "by_category": {
            key: summary(
                [
                    question
                    for question in dataset.questions
                    if question.category == key
                ],
                rankings,
            )
            for key in sorted({question.category for question in dataset.questions})
        },
        "ranked_ids": rankings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=("fts", "dense", "rrf"))
    parser.add_argument("corpus", type=Path)
    parser.add_argument("development", type=Path)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument(
        "--reranker-dir", type=Path, help="optional pinned MiniLM model files"
    )
    parser.add_argument(
        "--candidate-depth", type=int, help="candidates per method for RRF"
    )
    parser.add_argument("--commit", required=True)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument(
        "--scopes", type=Path, help="explicit scope annotations by question ID"
    )
    parser.add_argument("--scope-mode", choices=("programme", "audience", "both"))
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}", args.commit):
        parser.error("--commit requires the full lowercase SHA")
    if (args.scopes is None) != (args.scope_mode is None):
        parser.error("--scopes and --scope-mode must be supplied together")
    engine = None
    try:
        corpus = Corpus.model_validate_json(args.corpus.read_bytes())
        dataset = Dataset.model_validate_json(args.development.read_bytes())
        scopes = SCOPES.validate_json(args.scopes.read_bytes()) if args.scopes else None
        engine = make_engine(Settings())
        print(
            json.dumps(
                measure(
                    engine,
                    corpus,
                    dataset,
                    method=args.method,
                    model_dir=args.model_dir,
                    commit=args.commit,
                    repeats=args.repeats,
                    candidate_depth=args.candidate_depth,
                    scopes=scopes,
                    scope_mode=args.scope_mode,
                    reranker_dir=args.reranker_dir,
                ),
                indent=2,
                ensure_ascii=True,
            )
        )
        return 0
    except (OSError, ValueError, SQLAlchemyError, RuntimeError) as exc:
        print(
            f"Comparison failed ({type(exc).__name__}). "
            "Check corpus, model and migrations.",
            file=sys.stderr,
        )
    finally:
        if engine is not None:
            engine.dispose()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
