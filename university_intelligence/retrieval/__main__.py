"""Freeze, index or search a structured evidence corpus."""

import argparse
import sys
from dataclasses import asdict
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from university_intelligence.config import Settings
from university_intelligence.ingestion.cli import emit
from university_intelligence.persistence.db import make_engine
from university_intelligence.retrieval.corpus import AUDIENCES, Corpus, freeze
from university_intelligence.retrieval.hybrid import (
    DEFAULT_CANDIDATE_DEPTH,
    search_hybrid,
)
from university_intelligence.retrieval.rerank import rerank
from university_intelligence.retrieval.scope import PassageScope
from university_intelligence.retrieval.search import index_corpus, search


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "freeze", help="write the current live structured passages as JSON"
    )
    load = commands.add_parser("index", help="load a frozen corpus into PostgreSQL")
    load.add_argument("file", type=Path)
    dense_index = commands.add_parser(
        "dense-index", help="store BGE passage embeddings"
    )
    dense_index.add_argument("file", type=Path)
    dense_index.add_argument("--model-dir", type=Path, required=True)
    lookup = commands.add_parser("search", help="rank passages with full-text search")
    dense_lookup = commands.add_parser(
        "dense-search", help="rank passages by exact cosine"
    )
    hybrid_lookup = commands.add_parser(
        "hybrid-search", help="fuse full-text and exact cosine ranks"
    )
    dense_lookup.add_argument("--model-dir", type=Path, required=True)
    hybrid_lookup.add_argument("--model-dir", type=Path, required=True)
    hybrid_lookup.add_argument(
        "--candidate-depth", type=int, default=DEFAULT_CANDIDATE_DEPTH
    )
    for command in (lookup, dense_lookup, hybrid_lookup):
        command.add_argument("corpus")
        command.add_argument("query")
        command.add_argument("--limit", type=int, default=5)
        command.add_argument("--university", choices=("leeds", "birmingham", "york"))
        command.add_argument("--entry-year", type=int)
        command.add_argument("--programme", action="append", metavar="UNIVERSITY/KEY")
        command.add_argument("--audience", action="append", choices=tuple(AUDIENCES))
        command.add_argument(
            "--reranker-dir",
            type=Path,
            help="rescore the returned candidates with MiniLM",
        )
    args = parser.parse_args()
    engine = None
    try:
        engine = make_engine(Settings())
        if args.command == "freeze":
            print(freeze(engine).model_dump_json(indent=2, ensure_ascii=True))
        elif args.command in ("index", "dense-index"):
            corpus = Corpus.model_validate_json(args.file.read_bytes())
            if args.command == "dense-index":
                from university_intelligence.retrieval.dense import index_dense
                from university_intelligence.retrieval.encoder import BGEEncoder

                encoder = BGEEncoder(args.model_dir)
                status = {
                    **asdict(index_dense(engine, corpus, encoder)),
                    "encoder_id": encoder.id,
                }
            else:
                status = {"created": index_corpus(engine, corpus)}
            emit({"corpus_id": corpus.id, "passages": len(corpus.passages), **status})
        else:
            scope = {
                "limit": args.limit,
                "university": args.university,
                "entry_year": args.entry_year,
                "scope": PassageScope(
                    programmes=args.programme or (), audiences=args.audience or ()
                ),
            }
            with engine.connect() as connection:
                if args.command in ("dense-search", "hybrid-search"):
                    from university_intelligence.retrieval.dense import (
                        embed_query,
                        has_collection,
                        search_vector,
                    )
                    from university_intelligence.retrieval.encoder import BGEEncoder

                    encoder = BGEEncoder(args.model_dir)
                    if not has_collection(connection, args.corpus, encoder.id):
                        raise ValueError(
                            "Index this corpus with the selected encoder first"
                        )
                    vector = embed_query(encoder, args.query)
                    if args.command == "hybrid-search":
                        hits = search_hybrid(
                            connection,
                            args.corpus,
                            encoder.id,
                            args.query,
                            vector,
                            candidate_depth=args.candidate_depth,
                            **scope,
                        )
                    else:
                        hits = (
                            search_vector(
                                connection, args.corpus, encoder.id, vector, **scope
                            )
                            if vector is not None
                            else []
                        )
                else:
                    hits = search(connection, args.corpus, args.query, **scope)
                if args.reranker_dir is not None:
                    from university_intelligence.retrieval.cross_encoder import (
                        MiniLMReranker,
                    )

                    hits = rerank(MiniLMReranker(args.reranker_dir), args.query, hits)
                for hit in hits:
                    emit(hit)
        return 0
    except (SQLAlchemyError, OSError, ValueError, ImportError) as exc:
        print(
            f"Retrieval command failed ({type(exc).__name__}). "
            "Check inputs, migrations, and installed dependency groups.",
            file=sys.stderr,
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
