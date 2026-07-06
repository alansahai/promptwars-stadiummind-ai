"""FastAPI dependency-injection wiring for services."""
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.assistant import AssistantService
from app.services.crowd import CrowdService
from app.services.gemini import GeminiService, get_gemini
from app.services.incidents import IncidentService
from app.services.insights import InsightsService
from app.services.navigation import NavigationService

DbDep = Annotated[AsyncSession, Depends(get_db)]
GeminiDep = Annotated[GeminiService, Depends(get_gemini)]


def get_crowd_service(db: DbDep, gemini: GeminiDep) -> CrowdService:
    return CrowdService(db, gemini)


def get_navigation_service(db: DbDep, gemini: GeminiDep) -> NavigationService:
    return NavigationService(db, gemini)


def get_incident_service(db: DbDep, gemini: GeminiDep) -> IncidentService:
    return IncidentService(db, gemini)


def get_assistant_service(db: DbDep, gemini: GeminiDep) -> AssistantService:
    return AssistantService(db, gemini)


def get_insights_service(db: DbDep, gemini: GeminiDep) -> InsightsService:
    return InsightsService(db, gemini)
