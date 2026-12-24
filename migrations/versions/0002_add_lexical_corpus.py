"""Add immutable lexical corpora and a GIN index.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lexical_corpus",
        sa.Column("id", sa.String(64), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lexical_corpus")),
    )
    op.create_table(
        "lexical_passage",
        sa.Column("corpus_id", sa.String(64), nullable=False),
        sa.Column("passage_id", sa.String(160), nullable=False),
        sa.Column("university", sa.String(16), nullable=False),
        sa.Column("entry_year", sa.SmallInteger()),
        sa.Column("heading", sa.Text, nullable=False),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("provenance", JSONB(), nullable=False),
        sa.Column(
            "search_vector",
            TSVECTOR(),
            sa.Computed(
                "setweight(to_tsvector('pg_catalog.english', heading), 'A') || "
                "setweight(to_tsvector('pg_catalog.english', body), 'B')",
                persisted=True,
            ),
        ),
        sa.ForeignKeyConstraint(
            ["corpus_id"],
            ["lexical_corpus.id"],
            name=op.f("fk_lexical_passage_corpus_id_lexical_corpus"),
        ),
        sa.PrimaryKeyConstraint(
            "corpus_id", "passage_id", name=op.f("pk_lexical_passage")
        ),
    )
    op.create_index(
        "ix_lexical_passage_search_vector",
        "lexical_passage",
        ["search_vector"],
        postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index("ix_lexical_passage_search_vector", table_name="lexical_passage")
    op.drop_table("lexical_passage")
    op.drop_table("lexical_corpus")
