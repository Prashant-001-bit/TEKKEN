from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AssistantQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    programme_id: int | None = Field(default=None, gt=0)
    context: str = Field(default="", max_length=10000)
    conversation_id: int | None = Field(default=None, gt=0)


class AssistantAnswer(BaseModel):
    answer: str
    sources: list[str]
    grounded: bool = True
    conversation_id: int | None = None


class ConversationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    programme_id: int | None = Field(default=None, gt=0)
    title: str = Field(default="Research chat", min_length=2, max_length=120)


class ConversationRead(ConversationCreate):
    id: int
    created_at: str
    updated_at: str


class ConversationMessageRead(BaseModel):
    id: int
    conversation_id: int
    role: Literal["user", "assistant"]
    content: str
    sources: list[str]
    created_at: str
