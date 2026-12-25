"""Index and rank frozen passage corpora with PostgreSQL cover density."""

from sqlalchemy import Connection, Engine, insert, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from university_intelligence.persistence.schema import lexical_corpus, lexical_passage
from university_intelligence.retrieval.corpus import Corpus
from university_intelligence.retrieval.scope import PassageScope

MAX_QUERY_LENGTH = 500
MAX_RESULTS = 50

SEARCH = """
WITH terms AS (
    SELECT token
    FROM unnest(tsvector_to_array(to_tsvector('pg_catalog.english', :query))) AS token
), query AS (
    SELECT to_tsquery(
        'pg_catalog.simple', string_agg(quote_literal(token), ' | ')
    ) AS value
    FROM terms
)
SELECT p.passage_id, p.university, p.entry_year, p.heading, p.body, p.provenance,
       ts_rank_cd(p.search_vector, query.value) AS score
FROM lexical_passage AS p CROSS JOIN query
WHERE p.corpus_id = :corpus AND p.search_vector @@ query.value
{scope}
ORDER BY score DESC, p.passage_id COLLATE "C" ASC
LIMIT :limit
"""


def index_corpus(engine: Engine, corpus: Corpus) -> bool:
    identifier = corpus.id
    with engine.begin() as connection:
        created = connection.execute(
            pg_insert(lexical_corpus)
            .values(id=identifier)
            .on_conflict_do_nothing()
            .returning(lexical_corpus.c.id)
        ).scalar_one_or_none()
        if created is None:
            return False
        connection.execute(
            insert(lexical_passage),
            [
                {
                    "corpus_id": identifier,
                    "passage_id": passage.id,
                    "university": passage.university,
                    "entry_year": passage.entry_year,
                    "heading": passage.heading,
                    "body": passage.body,
                    "provenance": passage.provenance.model_dump(mode="json"),
                }
                for passage in corpus.passages
            ],
        )
    return True


def search(
    connection: Connection,
    corpus_id: str,
    query: str,
    *,
    limit: int = 5,
    university: str | None = None,
    entry_year: int | None = None,
    scope: PassageScope | None = None,
) -> list[dict[str, object]]:
    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(f"query must have at most {MAX_QUERY_LENGTH} characters")
    if not 1 <= limit <= MAX_RESULTS:
        raise ValueError(f"limit must be between 1 and {MAX_RESULTS}")
    if not query.strip():
        return []
    clauses = []
    parameters: dict[str, object] = {
        "query": query,
        "corpus": corpus_id,
        "limit": limit,
    }
    if university is not None:
        clauses.append("AND p.university = :university")
        parameters["university"] = university
    if entry_year is not None:
        clauses.append("AND p.entry_year = :entry_year")
        parameters["entry_year"] = entry_year
    if scope is not None:
        predicate, binds = scope.predicate()
        if predicate:
            clauses.append(f"AND {predicate}")
            parameters.update(binds)
    statement = text(SEARCH.format(scope="\n".join(clauses)))
    return [dict(row) for row in connection.execute(statement, parameters).mappings()]
