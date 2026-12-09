from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.chat_graph import build_chat_graph
from app.agents.chat_tools import build_context, make_tool_runner
from app.agents.loan_graph import get_loan_agent
from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.models.chat import ChatConversation, ChatConversationStatus, ChatMessage
from app.schemas.chat import ChatReply, ChatRequest, ConversationOut
from app.utils.audit import record as audit
from app.utils.db_helpers import get_profile_by_user_id
from app.utils.rate_limit import CHAT_MESSAGE, limit_by_user
from app.utils.llm import call_llm

router = APIRouter(prefix="/api/chat", tags=["Chat"])

EXPIRED_REPLY = "This conversation has ended. Please start a new conversation."


def get_chat_llm():
    """Override in tests to inject a fake LLM."""
    return call_llm


def _utcnow_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _naive(dt: datetime) -> datetime:
    return dt.astimezone(UTC).replace(tzinfo=None) if dt.tzinfo else dt


def _own_conversation(db: Session, conversation_id: str, user: User) -> ChatConversation:
    conv = db.get(ChatConversation, conversation_id)
    # Another user's id is indistinguishable from a missing one.
    if conv is None or conv.user_id != user.user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    return conv


def _history(db: Session, conversation_id: str) -> list[dict]:
    rows = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation_id, ChatMessage.role != "tool_result")
        .order_by(ChatMessage.message_id.desc())
        .limit(settings.CHAT_HISTORY_WINDOW)
    ).all()
    return [{"role": m.role, "content": m.content} for m in reversed(rows)]


def _ended(conv: ChatConversation) -> ChatReply:
    return ChatReply(
        thread_id=conv.conversation_id, reply=EXPIRED_REPLY,
        questions_asked=conv.questions_asked, intake_complete=False, expired=True,
    )


@router.post(
    "/message",
    response_model=ChatReply,
    dependencies=[Depends(limit_by_user("chat", CHAT_MESSAGE))],
)
def send_message(
    body: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    loan_agent=Depends(get_loan_agent),
    llm_call=Depends(get_chat_llm),
):
    profile = get_profile_by_user_id(db, current_user.user_id)
    if profile is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Create a profile first")

    now = _utcnow_naive()
    if body.thread_id:
        conv = _own_conversation(db, body.thread_id, current_user)
        idle = now - _naive(conv.last_message_at)
        if conv.status == ChatConversationStatus.ACTIVE and idle > timedelta(
            minutes=settings.CHAT_CONVERSATION_EXPIRY_MINUTES
        ):
            conv.status = ChatConversationStatus.EXPIRED
            db.commit()
        if conv.status != ChatConversationStatus.ACTIVE:
            return _ended(conv)
    else:
        conv = ChatConversation(
            conversation_id=str(uuid4()), user_id=current_user.user_id,
            intake_state={}, questions_asked=0, last_message_at=now,
        )
        db.add(conv)
        db.flush()

    history = _history(db, conv.conversation_id)
    graph = build_chat_graph(
        recommender=lambda state: loan_agent.invoke({"user_id": current_user.user_id, **state}),
        # user_id comes from the token here, never from anything the LLM produced.
        tool_runner=make_tool_runner(db, current_user, profile),
        llm_call=llm_call,
    )
    result = graph.invoke(
        {
            "message": body.message,
            "history": history,
            "intake": dict(conv.intake_state or {}),
            "questions_asked": conv.questions_asked,
            "context": build_context(db, profile),
        }
    )

    reply = result["reply"]
    conv.intake_state = result.get("intake", conv.intake_state)
    conv.questions_asked = result.get("questions_asked", conv.questions_asked)
    conv.last_message_at = _utcnow_naive()
    db.add(ChatMessage(conversation_id=conv.conversation_id, role="user", content=body.message))
    if result.get("tool_name"):
        db.add(ChatMessage(conversation_id=conv.conversation_id, role="tool_result",
                           content=f"{result['tool_name']}: {reply}"))
    db.add(ChatMessage(conversation_id=conv.conversation_id, role="assistant", content=reply))
    if result.get("guard_hit"):
        # Detail is a short category, never the customer text.
        audit(db, current_user.user_id, "chat_guard", "conversation", conv.conversation_id,
              outcome="blocked", detail=result["guard_hit"])
    if result.get("tool_name"):
        audit(db, current_user.user_id, "chat_tool", "conversation", conv.conversation_id,
              detail=result["tool_name"])
    db.commit()

    return ChatReply(
        thread_id=conv.conversation_id,
        reply=reply,
        questions_asked=conv.questions_asked,
        intake_complete=result.get("intake_complete", False),
        suggested_amounts=result.get("suggested_amounts"),
        prefill=result.get("prefill"),
        recommendations=result.get("recommendations", []),
    )


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    rows = db.scalars(
        select(ChatConversation)
        .where(ChatConversation.user_id == current_user.user_id)
        .order_by(ChatConversation.last_message_at.desc())
    ).all()
    return [
        ConversationOut(
            conversation_id=c.conversation_id, status=c.status.value,
            questions_asked=c.questions_asked, created_at=c.created_at,
            last_message_at=c.last_message_at,
        )
        for c in rows
    ]


@router.post("/conversations/{conversation_id}/close", response_model=ConversationOut)
def close_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = _own_conversation(db, conversation_id, current_user)
    conv.status = ChatConversationStatus.COMPLETED
    db.commit()
    return ConversationOut(
        conversation_id=conv.conversation_id, status=conv.status.value,
        questions_asked=conv.questions_asked, created_at=conv.created_at,
        last_message_at=conv.last_message_at,
    )
