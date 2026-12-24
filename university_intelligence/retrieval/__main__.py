"""Freeze, index or search a structured evidence corpus."""

import argparse
import sys
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from university_intelligence.config import Settings
from university_intelligence.ingestion.cli import emit
from university_intelligence.persistence.db import make_engine
from university_intelligence.retrieval.corpus import Corpus, freeze
from university_intelligence.retrieval.search import index_corpus, search


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "freeze", help="write the current live structured passages as JSON"
    )
    load = commands.add_parser("index", help="load a frozen corpus into PostgreSQL")
    load.add_argument("file", type=Path)
    lookup = commands.add_parser("search", help="rank passages in an indexed corpus")
    lookup.add_argument("corpus")
    lookup.add_argument("query")
    lookup.add_argument("--limit", type=int, default=5)
    lookup.add_argument("--university", choices=("leeds", "birmingham", "york"))
    lookup.add_argument("--entry-year", type=int)
    args = parser.parse_args()
    engine = None
    try:
        engine = make_engine(Settings())
        if args.command == "freeze":
            print(freeze(engine).model_dump_json(indent=2, ensure_ascii=True))
        elif args.command == "index":
            corpus = Corpus.model_validate_json(args.file.read_bytes())
            created = index_corpus(engine, corpus)
            emit(
                {
                    "corpus_id": corpus.id,
                    "passages": len(corpus.passages),
                    "created": created,
                }
            )
        else:
            with engine.connect() as connection:
                for hit in search(
                    connection,
                    args.corpus,
                    args.query,
                    limit=args.limit,
                    university=args.university,
                    entry_year=args.entry_year,
                ):
                    emit(hit)
        return 0
    except (SQLAlchemyError, OSError, ValueError) as exc:
        print(
            f"Retrieval command failed ({type(exc).__name__}). "
            "Check inputs and migrations.",
            file=sys.stderr,
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
