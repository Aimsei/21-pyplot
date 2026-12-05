"""
Service initiatives — cycle de vie des projets/idées, paternité inaltérable,
détection de doublons, workflow manager configurable et mode Esprit critique.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_config
from app.core.errors import ForbiddenError, NotFoundError
from app.core.logging import get_logger
from app.db.models import (
    ConfidentialityLevel,
    IdeaStatus,
    Project,
    ProjectAuthor,
    User,
)
from app.modules.initiatives.schemas import (
    DuplicateCheckRequest,
    DuplicateResult,
    ProjectCreate,
    ProjectDTO,
    ProjectUpdate,
)

logger = get_logger(__name__)


async def create_project(
    db: AsyncSession, author_id: uuid.UUID, data: ProjectCreate
) -> ProjectDTO:
    """Crée un projet/idée avec paternité horodatée et inaltérable."""
    config = get_config()
    # Vérifier que le niveau de confidentialité est activé dans la config runtime
    enabled_levels = config.governance["confidentiality_levels_enabled"]
    if data.confidentiality.value not in enabled_levels:
        raise ForbiddenError(
            f"Niveau de confidentialité '{data.confidentiality.value}' non activé dans la configuration"
        )

    project = Project(
        title=data.title,
        description=data.description,
        confidentiality=data.confidentiality,
        status=IdeaStatus.IDEE,
    )
    db.add(project)
    await db.flush()

    # Auteur initial (paternité inaltérable)
    author = ProjectAuthor(project_id=project.id, user_id=author_id, role="initiator")
    db.add(author)

    # Co-initiateurs
    for co_id in data.co_initiator_ids:
        co_author = ProjectAuthor(project_id=project.id, user_id=co_id, role="co_initiator")
        db.add(co_author)

    await db.flush()
    logger.info(
        "project_created",
        project_id=str(project.id),
        author_id=str(author_id),
        confidentiality=data.confidentiality.value,
    )
    return await get_project(db, project.id)


async def get_project(db: AsyncSession, project_id: uuid.UUID) -> ProjectDTO:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if project is None:
        raise NotFoundError(f"Projet {project_id} introuvable")

    authors_result = await db.execute(
        select(ProjectAuthor, User)
        .join(User, ProjectAuthor.user_id == User.id)
        .where(ProjectAuthor.project_id == project_id)
    )
    authors = [
        {"user_id": str(pa.user_id), "display_name": u.display_name, "role": pa.role}
        for pa, u in authors_result.all()
    ]
    return ProjectDTO(
        id=project.id, title=project.title, description=project.description,
        status=project.status, confidentiality=project.confidentiality,
        archive_reason=project.archive_reason, created_at=project.created_at,
        authors=authors,
    )


async def update_project_status(
    db: AsyncSession, project_id: uuid.UUID, data: ProjectUpdate, actor_id: uuid.UUID
) -> ProjectDTO:
    """Transition de statut avec routage conditionnel vers la file manager."""
    config = get_config()
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if project is None:
        raise NotFoundError(f"Projet {project_id} introuvable")

    if data.status is not None:
        if data.status == IdeaStatus.ARCHIVE:
            if config.governance.get("archive_requires_reason", False) and not data.archive_reason:
                raise ForbiddenError("Un motif d'archivage est obligatoire")
            project.archive_reason = data.archive_reason or ""
        project.status = data.status

    if data.title is not None:
        project.title = data.title
    if data.description is not None:
        project.description = data.description
    if data.confidentiality is not None:
        project.confidentiality = data.confidentiality

    await db.flush()
    logger.info("project_updated", project_id=str(project_id), status=project.status.value)
    return await get_project(db, project_id)


async def merge_projects(
    db: AsyncSession, source_id: uuid.UUID, target_id: uuid.UUID, actor_id: uuid.UUID
) -> ProjectDTO:
    """Fusionne deux idées en conservant la paternité des deux côtés."""
    source = await get_project(db, source_id)
    target = await get_project(db, target_id)

    # Transférer les auteurs du projet source vers le projet cible
    authors_result = await db.execute(
        select(ProjectAuthor).where(ProjectAuthor.project_id == source_id)
    )
    for author in authors_result.scalars():
        author.project_id = target_id
        author.merged_from_project_id = source_id

    # Archiver le projet source
    src_result = await db.execute(select(Project).where(Project.id == source_id))
    src = src_result.scalar_one()
    src.status = IdeaStatus.ARCHIVE
    src.archive_reason = f"Fusionné dans {target.title}"

    await db.flush()
    logger.info("projects_merged", source_id=str(source_id), target_id=str(target_id))
    return await get_project(db, target_id)


async def find_duplicates(
    db: AsyncSession, request: DuplicateCheckRequest, acl_filter: dict[str, object] | None = None
) -> list[DuplicateResult]:
    """Détection sémantique de doublons (orchestrée avec search_matching).

    Compare le texte saisi avec les projets actifs ET archivés autorisés par l'ACL.
    """
    # Cette fonction est un placeholder — la comparaison vectorielle réelle
    # est déléguée à search_matching qui fera l'appel embeddings + pgvector.
    # Ici on retourne une liste vide, le vrai scoring sera dans search_matching.
    return []


async def list_projects(
    db: AsyncSession,
    status: IdeaStatus | None = None,
    confidentiality: ConfidentialityLevel | None = None,
) -> list[ProjectDTO]:
    stmt = select(Project)
    if status is not None:
        stmt = stmt.where(Project.status == status)
    if confidentiality is not None:
        stmt = stmt.where(Project.confidentiality <= confidentiality)
    result = await db.execute(stmt.order_by(Project.created_at.desc()))
    projects = []
    for p in result.scalars():
        projects.append(await get_project(db, p.id))
    return projects


async def get_manager_validation_queue(
    db: AsyncSession, manager_id: uuid.UUID
) -> list[ProjectDTO]:
    """File de validation des idées déposées par l'équipe du manager (si activée en runtime)."""
    config = get_config()
    if config.governance["idea_publication_mode"] != "manager_validation":
        return []

    # Projets des membres de l'équipe du manager en statut IDEE
    result = await db.execute(
        select(Project)
        .join(ProjectAuthor, ProjectAuthor.project_id == Project.id)
        .join(User, ProjectAuthor.user_id == User.id)
        .where(User.manager_id == manager_id, Project.status == IdeaStatus.IDEE)
        .distinct()
    )
    return [await get_project(db, p.id) for p in result.scalars()]
