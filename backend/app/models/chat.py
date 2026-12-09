import enum
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.mixins import CreatedAtMixin, _now


class ChatConversationStatus(str, enum.Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    EXPIRED = "expired"


class ChatConversation(CreatedAtMixin, Base):
    __tablename__ = "chat_conversations"

    conversation_id: Mapped[str] = mapped_column(String(36), primary_key=True)  # UUID
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), index=True)
    intake_state: Mapped[dict] = mapped_column(JSON, default=dict)
    questions_asked: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[ChatConversationStatus] = mapped_column(
        Enum(ChatConversationStatus), default=ChatConversationStatus.ACTIVE
    )
    last_message_at: Mapped[datetime] = mapped_column(DateTime, default=_now)


class ChatMessage(CreatedAtMixin, Base):
    __tablename__ = "chat_messages"

    message_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("chat_conversations.conversation_id"), index=True
    )
    role: Mapped[str] = mapped_column(String(20))  # user | assistant | tool_result
    content: Mapped[str] = mapped_column(Text)
