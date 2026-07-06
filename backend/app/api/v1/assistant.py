"""Fan Assistant and Volunteer Copilot endpoints."""
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_assistant_service
from app.core.security import Role, TokenPayload, get_current_user, require_role
from app.schemas.assistant import (
    ActionPlanRequest,
    ActionPlanResponse,
    ChatRequest,
    ChatResponse,
    TranslateRequest,
    TranslateResponse,
)
from app.services.assistant import AssistantService

router = APIRouter(prefix="/assistant", tags=["assistant"])

AssistantDep = Annotated[AssistantService, Depends(get_assistant_service)]


@router.post("/fan/chat", response_model=ChatResponse)
async def fan_chat(
    payload: ChatRequest, service: AssistantDep, _: Annotated[TokenPayload, Depends(get_current_user)]
):
    return await service.fan_chat(payload)


@router.post("/volunteer/chat", response_model=ChatResponse)
async def volunteer_chat(
    payload: ChatRequest,
    service: AssistantDep,
    _: Annotated[TokenPayload, Depends(require_role(Role.VOLUNTEER))],
):
    return await service.volunteer_chat(payload)


@router.post("/translate", response_model=TranslateResponse)
async def translate(
    payload: TranslateRequest, service: AssistantDep, _: Annotated[TokenPayload, Depends(get_current_user)]
):
    return await service.translate(payload)


@router.post("/volunteer/action-plan", response_model=ActionPlanResponse)
async def action_plan(
    payload: ActionPlanRequest,
    service: AssistantDep,
    _: Annotated[TokenPayload, Depends(require_role(Role.VOLUNTEER))],
):
    return await service.action_plan(payload)
