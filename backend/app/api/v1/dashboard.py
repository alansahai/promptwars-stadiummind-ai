"""Operations Dashboard and AI Insights endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_insights_service
from app.core.security import Role, TokenPayload, require_role
from app.schemas.dashboard import DashboardResponse, InsightsResponse
from app.services.insights import InsightsService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

InsightsDep = Annotated[InsightsService, Depends(get_insights_service)]
OperatorUser = Annotated[TokenPayload, Depends(require_role(Role.OPERATOR))]


@router.get("", response_model=DashboardResponse)
async def dashboard(service: InsightsDep, _: OperatorUser):
    return await service.dashboard()


@router.get("/insights", response_model=InsightsResponse)
async def insights(service: InsightsDep, _: OperatorUser):
    return await service.ai_insights()
