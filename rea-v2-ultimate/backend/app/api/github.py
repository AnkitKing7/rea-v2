"""GitHub research API — Phase 3."""

from fastapi import APIRouter, HTTPException, Query
from app.services.github.client import GitHubClient

router = APIRouter(prefix="/github", tags=["GitHub"])


@router.get("/search")
async def search_repos(q: str = Query(..., min_length=1), per_page: int = Query(10, ge=1, le=30)):
    client = GitHubClient()
    try:
        repos = await client.search_repositories(q, per_page=per_page)
        return {"count": len(repos), "repositories": [r.to_dict() for r in repos]}
    except PermissionError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
