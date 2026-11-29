from fastapi import APIRouter
from app.services.coding_agents import detect_coding_agents

router = APIRouter(prefix="/coding-agents", tags=["Coding Agents"])


@router.get("/")
async def list_coding_agents():
    agents = detect_coding_agents()
    return {"count": len(agents), "agents": [a.to_dict() for a in agents]}
