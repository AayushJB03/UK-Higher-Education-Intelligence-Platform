"""create evidence persistence

Revision ID: 0001
Revises:
Create Date: 2026-12-24 21:28:52.523532
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "source_document",
        sa.Column("id", sa.String(length=3), nullable=False),
        sa.Column("university", sa.String(length=16), nullable=False),
        sa.CheckConstraint(
            "university IN ('leeds', 'birmingham', 'york')",
            name=op.f("ck_source_document_university"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_source_document")),
    )
    op.create_table(
        "source_version",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("source_id", sa.String(length=3), nullable=False),
        sa.Column("fetch_url", sa.Text(), nullable=False),
        sa.Column("citation_url", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("raw_sha256", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["source_document.id"],
            name=op.f("fk_source_version_source_id_source_document"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_source_version")),
        sa.UniqueConstraint(
            "source_id",
            "fetch_url",
            "raw_sha256",
            name=op.f("uq_source_version_source_id_fetch_url_raw_sha256"),
        ),
        sa.UniqueConstraint(
            "source_id", "id", name=op.f("uq_source_version_source_id_id")
        ),
    )
    op.create_table(
        "extraction_batch",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("source_id", sa.String(length=3), nullable=False),
        sa.Column("version_id", sa.BigInteger(), nullable=False),
        sa.Column("mode", sa.String(length=8), nullable=False),
        sa.Column("parser_version", sa.String(length=64), nullable=False),
        sa.Column("extractor_version", sa.String(length=64), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.CheckConstraint(
            "mode IN ('live', 'replay')", name=op.f("ck_extraction_batch_mode")
        ),
        sa.ForeignKeyConstraint(
            ["source_id", "version_id"],
            ["source_version.source_id", "source_version.id"],
            name=op.f("fk_extraction_batch_source_id_version_id_source_version"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_extraction_batch")),
        sa.UniqueConstraint(
            "source_id",
            "mode",
            "id",
            name=op.f("uq_extraction_batch_source_id_mode_id"),
        ),
        sa.UniqueConstraint(
            "version_id",
            "mode",
            "parser_version",
            "extractor_version",
            name=op.f(
                "uq_extraction_batch_version_id_mode_parser_version_extractor_version"
            ),
        ),
    )
    op.create_table(
        "evidence_excerpt",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("batch_id", sa.BigInteger(), nullable=False),
        sa.Column("locator", sa.Text(), nullable=False),
        sa.Column("excerpt_sha256", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(
            ["batch_id"],
            ["extraction_batch.id"],
            name=op.f("fk_evidence_excerpt_batch_id_extraction_batch"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_evidence_excerpt")),
        sa.UniqueConstraint(
            "batch_id", "id", name=op.f("uq_evidence_excerpt_batch_id_id")
        ),
        sa.UniqueConstraint(
            "batch_id",
            "locator",
            "excerpt_sha256",
            name=op.f("uq_evidence_excerpt_batch_id_locator_excerpt_sha256"),
        ),
    )
    op.create_table(
        "fact_observation",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("batch_id", sa.BigInteger(), nullable=False),
        sa.Column("fact_key", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("programme_key", sa.String(length=96), nullable=True),
        sa.Column("entry_year", sa.SmallInteger(), nullable=True),
        sa.Column("audience", sa.String(length=32), nullable=True),
        sa.Column("value", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("verification_status", sa.String(length=24), nullable=False),
        sa.CheckConstraint(
            "jsonb_typeof(value) = 'object'",
            name=op.f("ck_fact_observation_value_object"),
        ),
        sa.CheckConstraint(
            "verification_status = 'extracted'",
            name=op.f("ck_fact_observation_verification_status"),
        ),
        sa.CheckConstraint(
            "entry_year IS NULL OR entry_year BETWEEN 2000 AND 2100",
            name=op.f("ck_fact_observation_entry_year"),
        ),
        sa.ForeignKeyConstraint(
            ["batch_id"],
            ["extraction_batch.id"],
            name=op.f("fk_fact_observation_batch_id_extraction_batch"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_fact_observation")),
        sa.UniqueConstraint(
            "batch_id", "fact_key", name=op.f("uq_fact_observation_batch_id_fact_key")
        ),
        sa.UniqueConstraint(
            "batch_id", "id", name=op.f("uq_fact_observation_batch_id_id")
        ),
    )
    op.create_table(
        "source_observation",
        sa.Column("batch_id", sa.BigInteger(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["batch_id"],
            ["extraction_batch.id"],
            name=op.f("fk_source_observation_batch_id_extraction_batch"),
        ),
        sa.PrimaryKeyConstraint(
            "batch_id", "observed_at", name=op.f("pk_source_observation")
        ),
    )
    op.create_table(
        "fact_evidence",
        sa.Column("batch_id", sa.BigInteger(), nullable=False),
        sa.Column("fact_id", sa.BigInteger(), nullable=False),
        sa.Column("evidence_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["batch_id", "evidence_id"],
            ["evidence_excerpt.batch_id", "evidence_excerpt.id"],
            name=op.f("fk_fact_evidence_batch_id_evidence_id_evidence_excerpt"),
        ),
        sa.ForeignKeyConstraint(
            ["batch_id", "fact_id"],
            ["fact_observation.batch_id", "fact_observation.id"],
            name=op.f("fk_fact_evidence_batch_id_fact_id_fact_observation"),
        ),
        sa.PrimaryKeyConstraint(
            "batch_id", "fact_id", "evidence_id", name=op.f("pk_fact_evidence")
        ),
    )
    op.create_table(
        "source_publication",
        sa.Column("source_id", sa.String(length=3), nullable=False),
        sa.Column("mode", sa.String(length=8), nullable=False),
        sa.Column("batch_id", sa.BigInteger(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["batch_id", "observed_at"],
            ["source_observation.batch_id", "source_observation.observed_at"],
            name=op.f("fk_source_publication_batch_id_observed_at_source_observation"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id", "mode", "batch_id"],
            [
                "extraction_batch.source_id",
                "extraction_batch.mode",
                "extraction_batch.id",
            ],
            name=op.f("fk_source_publication_source_id_mode_batch_id_extraction_batch"),
        ),
        sa.PrimaryKeyConstraint(
            "source_id", "mode", name=op.f("pk_source_publication")
        ),
    )


def downgrade() -> None:
    op.drop_table("source_publication")
    op.drop_table("fact_evidence")
    op.drop_table("source_observation")
    op.drop_table("fact_observation")
    op.drop_table("evidence_excerpt")
    op.drop_table("extraction_batch")
    op.drop_table("source_version")
    op.drop_table("source_document")
