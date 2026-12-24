"""Relational source identity and immutable observations."""

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR

metadata = sa.MetaData(
    naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }
)


def identity() -> sa.Column[int]:
    return sa.Column("id", sa.BigInteger, sa.Identity(), primary_key=True)


source = sa.Table(
    "source_document",
    metadata,
    sa.Column("id", sa.String(3), primary_key=True),
    sa.Column("university", sa.String(16), nullable=False),
    sa.CheckConstraint(
        "university IN ('leeds', 'birmingham', 'york')", name="university"
    ),
)
version = sa.Table(
    "source_version",
    metadata,
    identity(),
    sa.Column("source_id", sa.ForeignKey("source_document.id"), nullable=False),
    sa.Column("fetch_url", sa.Text, nullable=False),
    sa.Column("citation_url", sa.Text, nullable=False),
    sa.Column("title", sa.Text, nullable=False),
    sa.Column("raw_sha256", sa.String(64), nullable=False),
    sa.UniqueConstraint("source_id", "fetch_url", "raw_sha256"),
    sa.UniqueConstraint("source_id", "id"),
)
batch = sa.Table(
    "extraction_batch",
    metadata,
    identity(),
    sa.Column("source_id", sa.String(3), nullable=False),
    sa.Column("version_id", sa.BigInteger, nullable=False),
    sa.Column("mode", sa.String(8), nullable=False),
    sa.Column("parser_version", sa.String(64), nullable=False),
    sa.Column("extractor_version", sa.String(64), nullable=False),
    sa.Column("content_sha256", sa.String(64), nullable=False),
    sa.ForeignKeyConstraint(
        ["source_id", "version_id"], ["source_version.source_id", "source_version.id"]
    ),
    sa.UniqueConstraint("source_id", "mode", "id"),
    sa.UniqueConstraint("version_id", "mode", "parser_version", "extractor_version"),
    sa.CheckConstraint("mode IN ('live', 'replay')", name="mode"),
)
evidence = sa.Table(
    "evidence_excerpt",
    metadata,
    identity(),
    sa.Column("batch_id", sa.ForeignKey("extraction_batch.id"), nullable=False),
    sa.Column("locator", sa.Text, nullable=False),
    sa.Column("excerpt_sha256", sa.String(64), nullable=False),
    sa.UniqueConstraint("batch_id", "locator", "excerpt_sha256"),
    sa.UniqueConstraint("batch_id", "id"),
)
fact = sa.Table(
    "fact_observation",
    metadata,
    identity(),
    sa.Column("batch_id", sa.ForeignKey("extraction_batch.id"), nullable=False),
    sa.Column("fact_key", sa.String(64), nullable=False),
    sa.Column("kind", sa.String(32), nullable=False),
    sa.Column("programme_key", sa.String(96)),
    sa.Column("entry_year", sa.SmallInteger),
    sa.Column("audience", sa.String(32)),
    sa.Column("value", JSONB, nullable=False),
    sa.Column("verification_status", sa.String(24), nullable=False),
    sa.UniqueConstraint("batch_id", "fact_key"),
    sa.UniqueConstraint("batch_id", "id"),
    sa.CheckConstraint(
        "entry_year IS NULL OR entry_year BETWEEN 2000 AND 2100", name="entry_year"
    ),
    sa.CheckConstraint("jsonb_typeof(value) = 'object'", name="value_object"),
    sa.CheckConstraint("verification_status = 'extracted'", name="verification_status"),
)
fact_evidence = sa.Table(
    "fact_evidence",
    metadata,
    sa.Column("batch_id", sa.BigInteger, primary_key=True),
    sa.Column("fact_id", sa.BigInteger, primary_key=True),
    sa.Column("evidence_id", sa.BigInteger, primary_key=True),
    sa.ForeignKeyConstraint(
        ["batch_id", "fact_id"], ["fact_observation.batch_id", "fact_observation.id"]
    ),
    sa.ForeignKeyConstraint(
        ["batch_id", "evidence_id"],
        ["evidence_excerpt.batch_id", "evidence_excerpt.id"],
    ),
)
observation = sa.Table(
    "source_observation",
    metadata,
    sa.Column("batch_id", sa.ForeignKey("extraction_batch.id"), primary_key=True),
    sa.Column("observed_at", sa.DateTime(timezone=True), primary_key=True),
)
publication = sa.Table(
    "source_publication",
    metadata,
    sa.Column("source_id", sa.String(3), primary_key=True),
    sa.Column("mode", sa.String(8), primary_key=True),
    sa.Column("batch_id", sa.BigInteger, nullable=False),
    sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    sa.ForeignKeyConstraint(
        ["source_id", "mode", "batch_id"],
        ["extraction_batch.source_id", "extraction_batch.mode", "extraction_batch.id"],
    ),
    sa.ForeignKeyConstraint(
        ["batch_id", "observed_at"],
        ["source_observation.batch_id", "source_observation.observed_at"],
    ),
)
lexical_corpus = sa.Table(
    "lexical_corpus",
    metadata,
    sa.Column("id", sa.String(64), primary_key=True),
)
LEXICAL_VECTOR = (
    "setweight(to_tsvector('pg_catalog.english', heading), 'A') || "
    "setweight(to_tsvector('pg_catalog.english', body), 'B')"
)
lexical_passage = sa.Table(
    "lexical_passage",
    metadata,
    sa.Column("corpus_id", sa.ForeignKey("lexical_corpus.id"), primary_key=True),
    sa.Column("passage_id", sa.String(160), primary_key=True),
    sa.Column("university", sa.String(16), nullable=False),
    sa.Column("entry_year", sa.SmallInteger),
    sa.Column("heading", sa.Text, nullable=False),
    sa.Column("body", sa.Text, nullable=False),
    sa.Column("provenance", JSONB, nullable=False),
    sa.Column("search_vector", TSVECTOR, sa.Computed(LEXICAL_VECTOR, persisted=True)),
)
sa.Index(
    "ix_lexical_passage_search_vector",
    lexical_passage.c.search_vector,
    postgresql_using="gin",
)

EMBEDDING_DIMENSIONS = 384
dense_collection = sa.Table(
    "dense_collection",
    metadata,
    sa.Column("corpus_id", sa.ForeignKey("lexical_corpus.id"), primary_key=True),
    sa.Column("encoder_id", sa.String(160), primary_key=True),
)
dense_embedding = sa.Table(
    "dense_embedding",
    metadata,
    sa.Column("corpus_id", sa.String(64), primary_key=True),
    sa.Column("encoder_id", sa.String(160), primary_key=True),
    sa.Column("passage_id", sa.String(160), primary_key=True),
    sa.Column("embedding", Vector(EMBEDDING_DIMENSIONS), nullable=False),
    sa.ForeignKeyConstraint(
        ["corpus_id", "encoder_id"],
        ["dense_collection.corpus_id", "dense_collection.encoder_id"],
    ),
    sa.ForeignKeyConstraint(
        ["corpus_id", "passage_id"],
        ["lexical_passage.corpus_id", "lexical_passage.passage_id"],
    ),
)
