"""Project and website related models."""

from typing import Optional, Any
from sqlalchemy import String, Text, ForeignKey, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Project(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="created")
    owner_id: Mapped[Optional[str]] = mapped_column(String(100))
    settings: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, default=dict)

    websites: Mapped[list["Website"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class Website(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "websites"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    domain: Mapped[Optional[str]] = mapped_column(String(255))
    title: Mapped[Optional[str]] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(String(50), default="pending")
    analysis_depth: Mapped[str] = mapped_column(String(50), default="standard")
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    meta: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, default=dict)

    project: Mapped["Project"] = relationship(back_populates="websites")
    pages: Mapped[list["WebsitePage"]] = relationship(
        back_populates="website", cascade="all, delete-orphan"
    )


class WebsitePage(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "website_pages"

    website_id: Mapped[str] = mapped_column(
        ForeignKey("websites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    path: Mapped[Optional[str]] = mapped_column(String(1024))
    title: Mapped[Optional[str]] = mapped_column(String(512))
    meta_description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="discovered")
    depth: Mapped[int] = mapped_column(Integer, default=0)
    screenshot_path: Mapped[Optional[str]] = mapped_column(String(1024))
    analysis: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, default=dict)

    website: Mapped["Website"] = relationship(back_populates="pages")
    sections: Mapped[list["PageSection"]] = relationship(
        back_populates="page", cascade="all, delete-orphan"
    )


class PageSection(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "page_sections"

    page_id: Mapped[str] = mapped_column(
        ForeignKey("website_pages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    selector: Mapped[Optional[str]] = mapped_column(String(512))
    position: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)
    background: Mapped[Optional[str]] = mapped_column(String(255))
    text_content: Mapped[Optional[str]] = mapped_column(Text)
    typography: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)
    colors: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)
    components: Mapped[Optional[list]] = mapped_column(JSON, default=list)
    ai_explanation: Mapped[Optional[str]] = mapped_column(Text)
    reconstruction_spec: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON)

    page: Mapped["WebsitePage"] = relationship(back_populates="sections")
