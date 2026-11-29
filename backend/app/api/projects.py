"""Projects API — database-backed."""

from __future__ import annotations

from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.project import Project, Website
from app.schemas.projects import (
    ProjectCreate,
    ProjectListOut,
    ProjectOut,
    ProjectUpdate,
)

router = APIRouter(prefix="/projects", tags=["Projects"])


def _domain_from_url(url: str) -> str | None:
    try:
        return urlparse(url).hostname
    except Exception:
        return None


@router.post("/", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(body: ProjectCreate, db: AsyncSession = Depends(get_db)):
    project = Project(
        name=body.name,
        description=body.description,
        status="created",
        settings=body.settings or {},
    )
    db.add(project)
    await db.flush()

    if body.website_url:
        website = Website(
            project_id=project.id,
            url=body.website_url,
            domain=_domain_from_url(body.website_url),
            status="pending",
            analysis_depth=body.analysis_depth,
        )
        db.add(website)

    await db.commit()
    # Re-load with relationships
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.websites))
        .where(Project.id == project.id)
    )
    project = result.scalar_one()
    return project


@router.get("/", response_model=ProjectListOut)
async def list_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Project).options(selectinload(Project.websites)).order_by(Project.created_at.desc())
    )
    projects = list(result.scalars().all())
    return ProjectListOut(count=len(projects), projects=projects)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.websites))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: str, body: ProjectUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.websites))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if body.name is not None:
        project.name = body.name
    if body.description is not None:
        project.description = body.description
    if body.status is not None:
        project.status = body.status
    if body.settings is not None:
        project.settings = body.settings

    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}")
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.delete(project)
    await db.commit()
    return {"deleted": True, "id": project_id}
