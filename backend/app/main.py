"""StadiumMind AI — FastAPI application entrypoint."""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1 import assistant, auth, crowd, dashboard, incidents, live, navigation
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.middleware import register_middleware
from app.seed import seed
from app.services.simulator import run_simulator

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.debug)
    await seed()
    simulator = asyncio.create_task(run_simulator())
    logger.info("%s v%s started (%s)", settings.app_name, settings.app_version, settings.environment)
    yield
    simulator.cancel()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI Operating System for FIFA World Cup 2026 Smart Stadium Operations",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )
    register_middleware(app)
    register_exception_handlers(app)

    for router in (auth.router, crowd.router, navigation.router, incidents.router, assistant.router, dashboard.router):
        app.include_router(router, prefix=settings.api_v1_prefix)
    app.include_router(live.router)  # WebSocket lives outside the versioned prefix

    @app.get("/health", tags=["health"])
    async def health() -> dict:
        return {"status": "ok", "service": settings.app_name, "version": settings.app_version}

    return app


app = create_app()
