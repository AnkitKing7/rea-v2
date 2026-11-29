"""Pydantic schemas for projects and websites."""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field, HttpUrl


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    website_url: Optional[str] = None
    analysis_depth: str = "standard"
    settings: Optional[dict[str, Any]] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[str] = None
    settings: Optional[dict[str, Any]] = None


class WebsiteOut(BaseModel):
    id: str
    url: str
    domain: Optional[str] = None
    title: Optional[str] = None
    status: str
    analysis_depth: str
    page_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    status: str
    owner_id: Optional[str] = None
    settings: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    websites: list[WebsiteOut] = []

    model_config = {"from_attributes": True}


class ProjectListOut(BaseModel):
    count: int
    projects: list[ProjectOut]
