"""Store exact pgvector embeddings on the frozen corpus.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "dense_collection",
        sa.Column("corpus_id", sa.String(64), nullable=False),
        sa.Column("encoder_id", sa.String(160), nullable=False),
        sa.ForeignKeyConstraint(
            ["corpus_id"],
            ["lexical_corpus.id"],
            name=op.f("fk_dense_collection_corpus_id_lexical_corpus"),
        ),
        sa.PrimaryKeyConstraint(
            "corpus_id",
            "encoder_id",
            name=op.f("pk_dense_collection"),
        ),
    )
    op.create_table(
        "dense_embedding",
        sa.Column("corpus_id", sa.String(64), nullable=False),
        sa.Column("encoder_id", sa.String(160), nullable=False),
        sa.Column("passage_id", sa.String(160), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.ForeignKeyConstraint(
            ["corpus_id", "encoder_id"],
            ["dense_collection.corpus_id", "dense_collection.encoder_id"],
            name=op.f("fk_dense_embedding_corpus_id_encoder_id_dense_collection"),
        ),
        sa.ForeignKeyConstraint(
            ["corpus_id", "passage_id"],
            ["lexical_passage.corpus_id", "lexical_passage.passage_id"],
            name=op.f("fk_dense_embedding_corpus_id_passage_id_lexical_passage"),
        ),
        sa.PrimaryKeyConstraint(
            "corpus_id",
            "encoder_id",
            "passage_id",
            name=op.f("pk_dense_embedding"),
        ),
    )


def downgrade() -> None:
    op.drop_table("dense_embedding")
    op.drop_table("dense_collection")
    # Other applications in this database may use the shared extension.
