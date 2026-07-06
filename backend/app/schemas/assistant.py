
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)
    language: str = Field(default="en", pattern="^[a-z]{2}$")


class ChatResponse(BaseModel):
    reply: str
    suggestions: list[str] = Field(default_factory=list)
    grounded_on: list[str] = Field(default_factory=list, description="Live data sources used")


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    target_language: str = Field(pattern="^[a-z]{2}$")


class TranslateResponse(BaseModel):
    translated: str
    source_language: str
    target_language: str


class ActionPlanRequest(BaseModel):
    situation: str = Field(min_length=4, max_length=4000)
    zone_code: str | None = Field(default=None, max_length=16)


class ActionPlanResponse(BaseModel):
    steps: list[str]
    escalate_to: str | None = None
    talking_points: list[str] = Field(default_factory=list)
