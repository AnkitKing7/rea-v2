"""GitHub API research client (official REST API)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

import httpx

from app.core.config import get_settings


@dataclass
class RepoSummary:
    full_name: str
    description: Optional[str]
    html_url: str
    stars: int
    forks: int
    language: Optional[str]
    license: Optional[str]
    topics: list[str] = field(default_factory=list)
    updated_at: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "full_name": self.full_name,
            "description": self.description,
            "html_url": self.html_url,
            "stars": self.stars,
            "forks": self.forks,
            "language": self.language,
            "license": self.license,
            "topics": self.topics,
            "updated_at": self.updated_at,
        }


class GitHubClient:
    def __init__(self, token: Optional[str] = None):
        settings = get_settings()
        self.token = token or settings.github_token
        self.base = "https://api.github.com"
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "REA-v2-Ultimate",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        self._headers = headers

    async def search_repositories(
        self, query: str, per_page: int = 10, sort: str = "stars"
    ) -> list[RepoSummary]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.get(
                f"{self.base}/search/repositories",
                params={"q": query, "per_page": per_page, "sort": sort},
                headers=self._headers,
            )
            if r.status_code == 401:
                raise PermissionError("GitHub authentication failed — set GITHUB_TOKEN")
            if r.status_code == 403:
                raise PermissionError("GitHub rate limit or forbidden")
            r.raise_for_status()
            items = r.json().get("items", [])
            repos: list[RepoSummary] = []
            for it in items:
                lic = it.get("license") or {}
                repos.append(
                    RepoSummary(
                        full_name=it.get("full_name", ""),
                        description=it.get("description"),
                        html_url=it.get("html_url", ""),
                        stars=it.get("stargazers_count", 0),
                        forks=it.get("forks_count", 0),
                        language=it.get("language"),
                        license=lic.get("spdx_id") or lic.get("name"),
                        topics=it.get("topics") or [],
                        updated_at=it.get("updated_at"),
                    )
                )
            return repos

    async def get_repo(self, full_name: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.get(
                f"{self.base}/repos/{full_name}",
                headers=self._headers,
            )
            r.raise_for_status()
            return r.json()
