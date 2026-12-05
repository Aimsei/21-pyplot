"""Initial PostgreSQL + pgvector + pg_trgm schema with 3-level ACL and triggers.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-05
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

from app.core.config_build import load_build_config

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
        return load_build_config(cfg_path).embedding.dimension
    return 384


def upgrade() -> None:
    dim = _embedding_dim()

    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")

    # 1. organization_config (snapshot/audit non sensible)
    op.create_table(
        "organization_config",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("config_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("organization_name", sa.String(200), nullable=False),
        sa.Column("build_version", sa.String(40), nullable=False),
        sa.Column("embedding_model", sa.String(200), nullable=False),
        sa.Column("embedding_dimension", sa.Integer(), nullable=False),
        sa.Column("config_snapshot", postgresql.JSONB(), nullable=False),
        sa.Column(
            "loaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # 2. security_groups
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
    )
    op.create_index("ix_security_groups_code", "security_groups", ["code"])

    # 3. departments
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
    )
    op.create_index("ix_departments_code", "departments", ["code"])

    # 4. job_descriptions
    op.create_table(
        "job_descriptions",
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
        "CREATE INDEX ix_job_descriptions_embedding_hnsw ON job_descriptions "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
    op.execute("CREATE INDEX ix_job_descriptions_tsv_gin ON job_descriptions USING gin (tsv)")
    op.execute(
        "CREATE INDEX ix_job_descriptions_title_trgm ON job_descriptions "
        "USING gin (title gin_trgm_ops)"
    )

    # 5. users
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
            nullable=False,
        ),
        sa.Column(
            "manager_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "job_description_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("job_descriptions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("availability_status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("focus_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("weekly_quota_max", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("is_volunteer_reviewer", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("departure_date", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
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
        sa.CheckConstraint(
            "role IN ('intern', 'employee', 'expert', 'manager', 'director', 'admin')",
            name="ck_users_users_role_valid",
        ),
        sa.CheckConstraint(
            "hierarchy_level >= 1 AND hierarchy_level <= 6",
            name="ck_users_users_hierarchy_level_range",
        ),
        sa.CheckConstraint(
            "availability_status IN ('open', 'urgent_only', 'focus')",
            name="ck_users_users_availability_status_valid",
        ),
        sa.CheckConstraint(
            "weekly_quota_max >= 1 AND weekly_quota_max <= 50",
            name="ck_users_users_weekly_quota_range",
        ),
        sa.CheckConstraint(
            "availability_status <> 'focus' OR focus_until IS NOT NULL",
            name="ck_users_users_focus_requires_end_date",
        ),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_index("ix_users_department_id", "users", ["department_id"])

    # 6. user_groups
    op.create_table(
        "user_groups",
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
            "granted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # 7. skills & user_skills (strictement découplé d'initiatives)
    op.create_table(
        "skills",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False, unique=True),
        sa.Column("slug", sa.String(160), nullable=False, unique=True),
        sa.Column("category", sa.String(100), nullable=False, server_default="Général"),
        sa.Column(
            "synonyms",
            postgresql.ARRAY(sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::text[]"),
        ),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("embedding", Vector(dim), nullable=True),
        sa.Column("tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_skills_slug", "skills", ["slug"])
    op.execute(
        "CREATE INDEX ix_skills_embedding_hnsw ON skills "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
    op.execute("CREATE INDEX ix_skills_tsv_gin ON skills USING gin (tsv)")
    op.execute("CREATE INDEX ix_skills_synonyms_gin ON skills USING gin (synonyms)")
    op.execute("CREATE INDEX ix_skills_name_trgm ON skills USING gin (name gin_trgm_ops)")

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
        sa.Column("source", sa.String(32), nullable=False, server_default="self_declared"),
        sa.Column("is_validated_by_user", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("is_hidden_by_user", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "last_practiced_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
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
        sa.UniqueConstraint("user_id", "skill_id", name="uq_user_skills_user_skill"),
        sa.CheckConstraint(
            "proficiency_level >= 1 AND proficiency_level <= 5",
            name="ck_user_skills_user_skills_proficiency_range",
        ),
        sa.CheckConstraint(
            "source IN ('sirh', 'connector_inferred', 'self_declared')",
            name="ck_user_skills_user_skills_source_valid",
        ),
    )
    op.create_index("ix_user_skills_user_id", "user_skills", ["user_id"])
    op.create_index("ix_user_skills_skill_id", "user_skills", ["skill_id"])

    # 8. initiatives (cloisonnement 3 niveaux + double indexation séparée)
    op.create_table(
        "initiatives",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(220), nullable=False),
        sa.Column("public_summary", sa.Text(), nullable=False),
        sa.Column("full_description", sa.Text(), nullable=True),
        sa.Column("public_embedding", Vector(dim), nullable=True),
        sa.Column("private_embedding", Vector(dim), nullable=True),
        sa.Column("public_tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column("private_tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column("visibility", sa.String(24), nullable=False, server_default="public"),
        sa.Column(
            "allowed_group_ids",
            postgresql.ARRAY(postgresql.UUID(as_uuid=True)),
            nullable=False,
            server_default=sa.text("'{}'::uuid[]"),
        ),
        sa.Column("status", sa.String(28), nullable=False, server_default="idea"),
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
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("validation_comment", sa.Text(), nullable=True),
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
        sa.CheckConstraint(
            "visibility IN ('public', 'summary_only', 'restricted')",
            name="ck_initiatives_initiatives_visibility_valid",
        ),
        sa.CheckConstraint(
            "status IN ('idea', 'pending_validation', 'scoping', 'in_progress', 'deployed', 'archived')",
            name="ck_initiatives_initiatives_status_valid",
        ),
        sa.CheckConstraint(
            "status <> 'archived' OR (archive_reason IS NOT NULL AND length(trim(archive_reason)) > 0)",
            name="ck_initiatives_initiatives_archive_reason_required",
        ),
        sa.CheckConstraint(
            "visibility = 'public' OR cardinality(allowed_group_ids) > 0",
            name="ck_initiatives_initiatives_restricted_requires_groups",
        ),
        sa.CheckConstraint(
            "visibility <> 'restricted' OR (public_embedding IS NULL AND public_tsv IS NULL)",
            name="ck_initiatives_initiatives_restricted_no_public_index",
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
    op.execute(
        "CREATE INDEX ix_initiatives_allowed_group_ids_gin ON initiatives "
        "USING gin (allowed_group_ids)"
    )
    op.execute(
        "CREATE INDEX ix_initiatives_title_trgm ON initiatives USING gin (title gin_trgm_ops)"
    )
    op.create_index("ix_initiatives_status_visibility", "initiatives", ["status", "visibility"])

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
        sa.Column("role", sa.String(24), nullable=False, server_default="contributor"),
        sa.Column(
            "joined_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("initiative_id", "user_id", "role", name="uq_init_member_role"),
        sa.CheckConstraint(
            "role IN ('initiator', 'co_initiator', 'lead', 'contributor', 'reviewer')",
            name="ck_initiative_members_initiative_members_role_valid",
        ),
    )
    op.create_index("ix_initiative_members_initiative_id", "initiative_members", ["initiative_id"])
    op.create_index("ix_initiative_members_user_id", "initiative_members", ["user_id"])

    op.create_table(
        "initiative_skills",
        sa.Column(
            "initiative_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("initiatives.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )

    op.create_table(
        "initiative_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "source_initiative_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("initiatives.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_initiative_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("initiatives.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("link_type", sa.String(24), nullable=False),
        sa.Column("similarity_score", sa.Float(), nullable=True),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "link_type IN ('merged_into', 'duplicate_of', 'synergy_with', 'supersedes')",
            name="ck_initiative_links_initiative_links_type_valid",
        ),
        sa.CheckConstraint(
            "source_initiative_id <> target_initiative_id",
            name="ck_initiative_links_initiative_links_no_self",
        ),
    )
    op.create_index(
        "ix_initiative_links_source_initiative_id", "initiative_links", ["source_initiative_id"]
    )
    op.create_index(
        "ix_initiative_links_target_initiative_id", "initiative_links", ["target_initiative_id"]
    )

    # 9. questions, question_votes, question_reroutes
    op.create_table(
        "questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "author_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(dim), nullable=True),
        sa.Column("tsv", postgresql.TSVECTOR(), nullable=True),
        sa.Column(
            "initial_referent_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "final_referent_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("resolution_notes", sa.Text(), nullable=True),
        sa.Column(
            "resolution_links",
            postgresql.ARRAY(sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::text[]"),
        ),
        sa.Column("resolution_attachment_ref", sa.String(500), nullable=True),
        sa.Column("is_temporary", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_expired", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("usefulness_score", sa.Integer(), nullable=False, server_default="0"),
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
        sa.CheckConstraint(
            "status IN ('open', 'resolved', 'unresolved', 'unknown')",
            name="ck_questions_questions_status_valid",
        ),
    )
    op.create_index("ix_questions_author_id", "questions", ["author_id"])
    op.create_index("ix_questions_final_referent_id", "questions", ["final_referent_id"])
    op.execute(
        "CREATE INDEX ix_questions_embedding_hnsw ON questions "
        "USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)"
    )
    op.execute("CREATE INDEX ix_questions_tsv_gin ON questions USING gin (tsv)")
    op.execute(
        "CREATE INDEX ix_questions_text_trgm ON questions USING gin (question_text gin_trgm_ops)"
    )

    op.create_table(
        "question_votes",
        sa.Column(
            "question_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("questions.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("is_useful", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.create_table(
        "question_reroutes",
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
        sa.Column(
            "redirected_by_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "from_user_id <> to_user_id",
            name="ck_question_reroutes_question_reroutes_distinct_users",
        ),
        sa.CheckConstraint(
            "step_order >= 1",
            name="ck_question_reroutes_question_reroutes_step_positive",
        ),
    )
    op.create_index("ix_question_reroutes_question_id", "question_reroutes", ["question_id"])
    op.create_index("ix_question_reroutes_from_user_id", "question_reroutes", ["from_user_id"])
    op.create_index("ix_question_reroutes_to_user_id", "question_reroutes", ["to_user_id"])

    # 10. solicitations (avec purge RGPD/CSE glissante)
    op.create_table(
        "solicitations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "question_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("questions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "requester_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "target_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "requester_department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "target_department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "primary_skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("urgency_level", sa.String(16), nullable=False, server_default="normal"),
        sa.Column("urgency_reason", sa.Text(), nullable=True),
        sa.Column("channel", sa.String(24), nullable=False, server_default="copy"),
        sa.Column("status", sa.String(20), nullable=False, server_default="sent"),
        sa.Column("was_useful", sa.Boolean(), nullable=True),
        sa.Column("anonymized_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "urgency_level IN ('normal', 'high', 'critical')",
            name="ck_solicitations_solicitations_urgency_valid",
        ),
        sa.CheckConstraint(
            "channel IN ('copy', 'mailto', 'teams', 'slack', 'mattermost', 'tchap')",
            name="ck_solicitations_solicitations_channel_valid",
        ),
        sa.CheckConstraint(
            "status IN ('sent', 'rerouted', 'resolved', 'unresolved', 'unknown')",
            name="ck_solicitations_solicitations_status_valid",
        ),
    )
    op.create_index("ix_solicitations_requester_id", "solicitations", ["requester_id"])
    op.create_index(
        "ix_solicitations_target_created", "solicitations", ["target_user_id", "created_at"]
    )
    op.execute(
        "CREATE INDEX ix_solicitations_pending_purge ON solicitations (created_at) "
        "WHERE anonymized_at IS NULL"
    )

    # 11. department_flow_aggregates (Phase 3 graphe anonymisé)
    op.create_table(
        "department_flow_aggregates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("period_week", sa.Date(), nullable=False),
        sa.Column(
            "source_department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_department_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("departments.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "skill_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("skills.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("solicitation_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("resolved_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rerouted_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "period_week",
            "source_department_id",
            "target_department_id",
            "skill_id",
            name="uq_dept_flow_week_pair_skill",
        ),
    )
    op.create_index(
        "ix_department_flow_aggregates_period_week",
        "department_flow_aggregates",
        ["period_week"],
    )

    # Triggers TSVECTOR automatiques (isolation stricte public_tsv vs private_tsv)
    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_job_descriptions_tsv() RETURNS trigger AS $$
        BEGIN
            NEW.tsv :=
                setweight(to_tsvector('french', coalesce(NEW.title, '')), 'A') ||
                setweight(to_tsvector('french', coalesce(NEW.summary, '')), 'B') ||
                setweight(to_tsvector('french', coalesce(NEW.responsibilities, '')), 'C');
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_job_descriptions_tsv
        BEFORE INSERT OR UPDATE OF title, summary, responsibilities ON job_descriptions
        FOR EACH ROW EXECUTE FUNCTION fn_job_descriptions_tsv()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_skills_tsv() RETURNS trigger AS $$
        BEGIN
            NEW.tsv :=
                setweight(to_tsvector('french', coalesce(NEW.name, '')), 'A') ||
                setweight(to_tsvector('simple', coalesce(array_to_string(NEW.synonyms, ' '), '')), 'A') ||
                setweight(to_tsvector('french', coalesce(NEW.category, '')), 'B') ||
                setweight(to_tsvector('french', coalesce(NEW.description, '')), 'C');
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_skills_tsv
        BEFORE INSERT OR UPDATE OF name, synonyms, category, description ON skills
        FOR EACH ROW EXECUTE FUNCTION fn_skills_tsv()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_initiatives_tsv() RETURNS trigger AS $$
        BEGIN
            IF NEW.visibility = 'public' THEN
                NEW.public_tsv :=
                    setweight(to_tsvector('french', coalesce(NEW.title, '')), 'A') ||
                    setweight(to_tsvector('french', coalesce(NEW.public_summary, '')), 'B') ||
                    setweight(to_tsvector('french', coalesce(NEW.full_description, '')), 'C');
                NEW.private_tsv := NULL;
            ELSIF NEW.visibility = 'summary_only' THEN
                -- Jamais full_description dans public_tsv !
                NEW.public_tsv :=
                    setweight(to_tsvector('french', coalesce(NEW.title, '')), 'A') ||
                    setweight(to_tsvector('french', coalesce(NEW.public_summary, '')), 'B');
                NEW.private_tsv :=
                    setweight(to_tsvector('french', coalesce(NEW.title, '')), 'A') ||
                    setweight(to_tsvector('french', coalesce(NEW.public_summary, '')), 'B') ||
                    setweight(to_tsvector('french', coalesce(NEW.full_description, '')), 'B');
            ELSE
                -- restricted : AUCUN index public
                NEW.public_tsv := NULL;
                NEW.private_tsv :=
                    setweight(to_tsvector('french', coalesce(NEW.title, '')), 'A') ||
                    setweight(to_tsvector('french', coalesce(NEW.public_summary, '')), 'B') ||
                    setweight(to_tsvector('french', coalesce(NEW.full_description, '')), 'B');
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_initiatives_tsv
        BEFORE INSERT OR UPDATE OF title, public_summary, full_description, visibility ON initiatives
        FOR EACH ROW EXECUTE FUNCTION fn_initiatives_tsv()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_initiatives_immutable_paternity() RETURNS trigger AS $$
        BEGIN
            IF NEW.created_by IS DISTINCT FROM OLD.created_by THEN
                RAISE EXCEPTION 'La paternité (created_by) d''une initiative est inaltérable';
            END IF;
            IF NEW.created_at IS DISTINCT FROM OLD.created_at THEN
                RAISE EXCEPTION 'L''horodatage initial (created_at) d''une initiative est inaltérable';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_initiatives_immutable_paternity
        BEFORE UPDATE ON initiatives
        FOR EACH ROW EXECUTE FUNCTION fn_initiatives_immutable_paternity()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_questions_tsv() RETURNS trigger AS $$
        BEGIN
            NEW.tsv :=
                setweight(to_tsvector('french', coalesce(NEW.question_text, '')), 'A') ||
                setweight(to_tsvector('simple', coalesce(NEW.question_text, '')), 'B') ||
                setweight(to_tsvector('french', coalesce(NEW.resolution_notes, '')), 'C');
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_questions_tsv
        BEFORE INSERT OR UPDATE OF question_text, resolution_notes ON questions
        FOR EACH ROW EXECUTE FUNCTION fn_questions_tsv()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_questions_tsv ON questions")
    op.execute("DROP FUNCTION IF EXISTS fn_questions_tsv()")
    op.execute("DROP TRIGGER IF EXISTS trg_initiatives_immutable_paternity ON initiatives")
    op.execute("DROP FUNCTION IF EXISTS fn_initiatives_immutable_paternity()")
    op.execute("DROP TRIGGER IF EXISTS trg_initiatives_tsv ON initiatives")
    op.execute("DROP FUNCTION IF EXISTS fn_initiatives_tsv()")
    op.execute("DROP TRIGGER IF EXISTS trg_skills_tsv ON skills")
    op.execute("DROP FUNCTION IF EXISTS fn_skills_tsv()")
    op.execute("DROP TRIGGER IF EXISTS trg_job_descriptions_tsv ON job_descriptions")
    op.execute("DROP FUNCTION IF EXISTS fn_job_descriptions_tsv()")

    op.drop_table("department_flow_aggregates")
    op.drop_table("solicitations")
    op.drop_table("question_reroutes")
    op.drop_table("question_votes")
    op.drop_table("questions")
    op.drop_table("initiative_links")
    op.drop_table("initiative_skills")
    op.drop_table("initiative_members")
    op.drop_table("initiatives")
    op.drop_table("user_skills")
    op.drop_table("skills")
    op.drop_table("user_groups")
    op.drop_table("users")
    op.drop_table("job_descriptions")
    op.drop_table("departments")
    op.drop_table("security_groups")
    op.drop_table("organization_config")
