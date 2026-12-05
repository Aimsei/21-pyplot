"""Schéma initial PostgreSQL + pgvector + pg_trgm avec ACL 3 niveaux et triggers.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-06
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _embedding_dim() -> int:
    override = os.environ.get("EMBEDDING_DIMENSION")
    if override:
        return int(override)
    cfg_path = Path(os.environ.get("BUILD_CONFIG_PATH", "../config/build/build.yaml"))
    if cfg_path.exists():
        from app.core.config_build import load_build_config

        return load_build_config(cfg_path).embedding.dimension
    return 384


def upgrade() -> None:
    dim = _embedding_dim()

    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")

    # ── 1. security_groups ──────────────────────────────────────────────
    op.create_table(
        "security_groups",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(80), nullable=False, unique=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_security_groups_code", "security_groups", ["code"])

    # ── 2. departments ──────────────────────────────────────────────────
    op.create_table(
        "departments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column(
            "parent_department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("site_location", sa.String(120), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_departments_code", "departments", ["code"])

    # ── 3. job_profiles ─────────────────────────────────────────────────
    op.create_table(
        "job_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("responsibilities", sa.Text(), nullable=False, server_default=""),
        sa.Column("embedding", Vector(dim), nullable=True),
        sa.Column("tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.execute(
        "CREATE INDEX ix_job_profiles_embedding_hnsw ON job_profiles "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
    op.execute("CREATE INDEX ix_job_profiles_tsv_gin ON job_profiles USING gin (tsv)")

    # ── 4. users ────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("sso_subject", sa.String(200), nullable=False, unique=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(180), nullable=False),
        sa.Column("role", sa.String(32), nullable=False, server_default="employee"),
        sa.Column("hierarchy_level", sa.Integer(), nullable=False, server_default="2"),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "job_profile_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("job_profiles.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("availability_status", sa.String(32), nullable=False, server_default="available"),
        sa.Column("focus_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("weekly_quota_max", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("is_volunteer_reviewer", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("departure_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_department", "users", ["department_id"])

    # ── 5. user_security_groups (M2M) ───────────────────────────────────
    op.create_table(
        "user_security_groups",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "group_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("security_groups.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # ── 6. skills ───────────────────────────────────────────────────────
    op.create_table(
        "skills",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False, unique=True),
        sa.Column("category", sa.String(100), nullable=False, server_default="general"),
        sa.Column("synonyms", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("embedding", Vector(dim), nullable=True),
        sa.Column("tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.execute(
        "CREATE INDEX ix_skills_embedding_hnsw ON skills "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
    op.execute("CREATE INDEX ix_skills_tsv_gin ON skills USING gin (tsv)")
    op.execute("CREATE INDEX ix_skills_name_trgm ON skills USING gin (name gin_trgm_ops)")

    # ── 7. user_skills ──────────────────────────────────────────────────
    op.create_table(
        "user_skills",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("proficiency_level", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("validation_status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_practiced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("user_id", "skill_id", name="uq_user_skill"),
    )
    op.create_index("ix_user_skills_user", "user_skills", ["user_id"])

    # ── 8. initiatives (ACL 3 niveaux, double embedding) ────────────────
    op.create_table(
        "initiatives",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("public_summary", sa.Text(), nullable=False),
        sa.Column("full_description", sa.Text(), nullable=True),
        sa.Column("visibility", sa.String(32), nullable=False, server_default="public"),
        sa.Column(
            "allowed_group_ids",
            postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("status", sa.String(32), nullable=False, server_default="idea"),
        sa.Column("archive_reason", sa.Text(), nullable=True),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "validated_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        # Double colonne d'embedding — JAMAIS dans la même requête
        sa.Column("public_embedding", Vector(dim), nullable=True),
        sa.Column("private_embedding", Vector(dim), nullable=True),
        sa.Column("public_tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column("private_tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        # Contraintes anti-fuite ACL
        sa.CheckConstraint(
            "visibility <> 'restricted' OR public_embedding IS NULL",
            name="ck_no_public_embedding_on_restricted",
        ),
        sa.CheckConstraint(
            "visibility <> 'public' OR private_embedding IS NULL",
            name="ck_no_private_embedding_on_public",
        ),
    )
    op.execute(
        "CREATE INDEX ix_initiatives_public_embedding_hnsw ON initiatives "
        "USING hnsw (public_embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64) "
        "WHERE visibility IN ('public', 'summary_only')"
    )
    op.execute(
        "CREATE INDEX ix_initiatives_private_embedding_hnsw ON initiatives "
        "USING hnsw (private_embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64) "
        "WHERE visibility IN ('summary_only', 'restricted')"
    )
    op.execute("CREATE INDEX ix_initiatives_public_tsv_gin ON initiatives USING gin (public_tsv)")
    op.execute("CREATE INDEX ix_initiatives_private_tsv_gin ON initiatives USING gin (private_tsv)")
    op.create_index("ix_initiatives_visibility", "initiatives", ["visibility"])
    op.create_index("ix_initiatives_status", "initiatives", ["status"])

    # ── 9. initiative_members ───────────────────────────────────────────
    op.create_table(
        "initiative_members",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "initiative_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("initiatives.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("member_role", sa.String(50), nullable=False, server_default="member"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_initiative_members_initiative", "initiative_members", ["initiative_id"])
    op.create_index("ix_initiative_members_user", "initiative_members", ["user_id"])

    # ── 10. initiative_skills ───────────────────────────────────────────
    op.create_table(
        "initiative_skills",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "initiative_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("initiatives.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # ── 11. initiative_links (doublons/synergies) ────────────────────────
    op.create_table(
        "initiative_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "initiative_a_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("initiatives.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "initiative_b_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("initiatives.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("link_type", sa.String(32), nullable=False, server_default="synergy"),
        sa.Column("similarity_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # ── 12. questions ───────────────────────────────────────────────────
    op.create_table(
        "questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "author_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="open"),
        sa.Column("is_temporary", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("embedding", Vector(dim), nullable=True),
        sa.Column("tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column("usefulness_score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "final_referent_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column("resolution_links", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("resolution_attachment_ref", sa.String(255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.execute(
        "CREATE INDEX ix_questions_embedding_hnsw ON questions "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
    op.execute("CREATE INDEX ix_questions_tsv_gin ON questions USING gin (tsv)")
    op.create_index("ix_questions_author", "questions", ["author_id"])

    # ── 13. rerouting_hops ──────────────────────────────────────────────
    op.create_table(
        "rerouting_hops",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "question_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("questions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "from_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "to_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("hop_order", sa.Integer(), nullable=False),
        sa.Column("feedback", sa.String(32), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_rerouting_hops_question", "rerouting_hops", ["question_id"])

    # ── 14. sollicitations ──────────────────────────────────────────────
    op.create_table(
        "sollicitations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "from_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "to_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("urgency_level", sa.String(32), nullable=False, server_default="normal"),
        sa.Column(
            "question_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("questions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("anonymized_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_sollicitations_to_user", "sollicitations", ["to_user_id"])
    op.create_index("ix_sollicitations_created", "sollicitations", ["created_at"])

    # ── Triggers de sécurité ────────────────────────────────────────────
    # Paternité immuable : created_by ne peut pas changer après création
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_initiative_creator_change()
        RETURNS TRIGGER AS $$
        BEGIN
            IF OLD.created_by IS DISTINCT FROM NEW.created_by THEN
                RAISE EXCEPTION 'created_by est immuable sur initiatives';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_initiative_creator_immutable
        BEFORE UPDATE ON initiatives
        FOR EACH ROW EXECUTE FUNCTION prevent_initiative_creator_change();
    """)

    # Trigger : un restricted ne doit jamais recevoir de public_embedding (défense en profondeur)
    op.execute("""
        CREATE OR REPLACE FUNCTION check_restricted_no_public_embedding()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.visibility = 'restricted' AND NEW.public_embedding IS NOT NULL THEN
                RAISE EXCEPTION 'Un projet restricted ne peut pas avoir de public_embedding';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER trg_restricted_no_public_embedding
        BEFORE INSERT OR UPDATE ON initiatives
        FOR EACH ROW EXECUTE FUNCTION check_restricted_no_public_embedding();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_restricted_no_public_embedding ON initiatives")
    op.execute("DROP TRIGGER IF EXISTS trg_initiative_creator_immutable ON initiatives")
    op.execute("DROP FUNCTION IF EXISTS check_restricted_no_public_embedding()")
    op.execute("DROP FUNCTION IF EXISTS prevent_initiative_creator_change()")
    for table in reversed(
        [
            "sollicitations",
            "rerouting_hops",
            "questions",
            "initiative_links",
            "initiative_skills",
            "initiative_members",
            "initiatives",
            "user_skills",
            "skills",
            "user_security_groups",
            "users",
            "job_profiles",
            "departments",
            "security_groups",
        ]
    ):
        op.drop_table(table)
    op.execute("DROP EXTENSION IF EXISTS vector CASCADE")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm CASCADE")
    op.execute("DROP EXTENSION IF EXISTS unaccent CASCADE")
