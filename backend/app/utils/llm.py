"""Provider-agnostic LLM access via LangChain (switch provider/model in .env)."""
from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import settings


class LLMError(Exception):
    """Raised when the model can't produce a usable response."""


@lru_cache
def get_llm() -> BaseChatModel:
    """Built lazily so importing this module never needs the network or a key."""
    kwargs = {"timeout": settings.LLM_TIMEOUT_SECONDS}
    if settings.LLM_API_KEY:
        kwargs["api_key"] = settings.LLM_API_KEY
    if settings.LLM_BASE_URL:
        kwargs["base_url"] = settings.LLM_BASE_URL
    return init_chat_model(
        settings.LLM_MODEL, model_provider=settings.LLM_PROVIDER, **kwargs
    )


def _extract_text(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(
        block.get("text", "")
        for block in content
        if isinstance(block, dict) and block.get("type") == "text"
    )


def call_llm(
    prompt: str,
    max_tokens: int = 1024,
    system: str | None = None,
    llm: BaseChatModel | None = None,
) -> str:
    """Send one prompt and return the text reply. `llm` is injectable for tests."""
    messages = [SystemMessage(system)] if system else []
    messages.append(HumanMessage(prompt))
    try:
        response = (llm or get_llm()).invoke(messages, max_tokens=max_tokens)
    except Exception as exc:  # provider SDK errors differ per provider
        raise LLMError(f"LLM request failed: {type(exc).__name__}") from exc

    text = _extract_text(response.content)
    if not text:
        raise LLMError("LLM returned no text content")
    return text
