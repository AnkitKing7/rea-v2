"""REA v2 Ultimate - FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse

from app.core.config import get_settings
from app.core.database import init_engine, create_all_tables, dispose_engine
from app.providers.gateway import gateway
from app.agents.registry import agent_registry
from app.services.mcp.manager import mcp_manager
from app.api import models as models_api
from app.api import agents as agents_api
from app.api import projects as projects_api
from app.api import analysis as analysis_api
from app.api import github as github_api
from app.api import ocr as ocr_api
from app.api import reconstruction as reconstruction_api
from app.api import mcp as mcp_api
from app.api import system as system_api
from app.api import coding_agents as coding_agents_api
from app.api import external_rea as external_rea_api

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    print(f"[REA] Starting {settings.app_name} ({settings.app_env})")
    # Database
    init_engine(echo=settings.debug)
    try:
        await create_all_tables()
        print("[REA] Database tables ready")
    except Exception as e:
        print(f"[REA] Database init warning: {e}")
        print("[REA] Set DATABASE_URL or start Postgres. Falling back may use SQLite if configured.")

    # Providers & agents
    init_results = await gateway.initialize()
    print(f"[REA] Providers initialized: {list(init_results.keys())}")
    agent_registry.initialize(gateway=gateway)
    print(f"[REA] Agents registered: {len(agent_registry.list_agents())}")
    mcp_manager.load()
    print(f"[REA] MCP configs loaded: {mcp_manager.health()['configured']}")
    yield
    await dispose_engine()
    print("[REA] Shutting down")


app = FastAPI(
    title=settings.app_name,
    version="2.0.0-ultimate",
    description="Autonomous AI Reverse Engineering & Website Intelligence Platform",
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(models_api.router, prefix=settings.api_prefix)
app.include_router(agents_api.router, prefix=settings.api_prefix)
app.include_router(projects_api.router, prefix=settings.api_prefix)
app.include_router(analysis_api.router, prefix=settings.api_prefix)
app.include_router(github_api.router, prefix=settings.api_prefix)
app.include_router(ocr_api.router, prefix=settings.api_prefix)
app.include_router(reconstruction_api.router, prefix=settings.api_prefix)
app.include_router(mcp_api.router, prefix=settings.api_prefix)
app.include_router(system_api.router, prefix=settings.api_prefix)
app.include_router(coding_agents_api.router, prefix=settings.api_prefix)
app.include_router(external_rea_api.router, prefix=settings.api_prefix)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": "2.0.0-ultimate",
        "env": settings.app_env,
    }


@app.get("/")
async def root():
    return {
        "message": "REA v2 Ultimate API",
        "docs": "/docs",
        "health": "/health",
        "api_prefix": settings.api_prefix,
        "endpoints": {
            "models": f"{settings.api_prefix}/models",
            "agents": f"{settings.api_prefix}/agents",
            "projects": f"{settings.api_prefix}/projects",
            "analysis": f"{settings.api_prefix}/analysis",
        },
    }
