from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.config import settings


class ChatRequest(BaseModel):
    thread_id: str | None = Field(None, max_length=36)
    message: str = Field(min_length=1, max_length=settings.CHAT_MAX_MESSAGE_LENGTH)


class ChatReply(BaseModel):
    thread_id: str
    reply: str
    questions_asked: int
    intake_complete: bool
    expired: bool = False
    suggested_amounts: dict[str, Any] | None = None
    prefill: dict[str, Any] | None = None
    recommendations: list[dict[str, Any]] = []


class ConversationOut(BaseModel):
    conversation_id: str
    status: str
    questions_asked: int
    created_at: datetime
    last_message_at: datetime
