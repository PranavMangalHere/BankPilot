from types import SimpleNamespace

import pytest

from app.utils.llm import LLMError, call_llm, get_llm


class FakeLLM:
    def __init__(self, content=None, error=None):
        self.calls = []
        self._content = content
        self._error = error

    def invoke(self, messages, **kwargs):
        self.calls.append((messages, kwargs))
        if self._error:
            raise self._error
        return SimpleNamespace(content=self._content)


def test_returns_text_and_forwards_max_tokens():
    fake = FakeLLM("hello")
    assert call_llm("hi", max_tokens=50, llm=fake) == "hello"
    messages, kwargs = fake.calls[0]
    assert kwargs == {"max_tokens": 50}
    assert [m.type for m in messages] == ["human"]
    assert messages[0].content == "hi"


def test_system_prompt_comes_first():
    fake = FakeLLM("ok")
    call_llm("hi", system="be brief", llm=fake)
    messages, _ = fake.calls[0]
    assert [m.type for m in messages] == ["system", "human"]


def test_block_style_content_is_joined_and_non_text_skipped():
    content = [
        {"type": "text", "text": "a"},
        {"type": "thinking", "thinking": "x"},
        {"type": "text", "text": "b"},
    ]
    assert call_llm("hi", llm=FakeLLM(content)) == "ab"


@pytest.mark.parametrize("content", ["", []])
def test_empty_response_raises(content):
    with pytest.raises(LLMError):
        call_llm("hi", llm=FakeLLM(content))


def test_provider_errors_are_wrapped_without_leaking_details():
    with pytest.raises(LLMError) as info:
        call_llm("hi", llm=FakeLLM(error=ConnectionError("secret-url")))
    assert "ConnectionError" in str(info.value)
    assert "secret-url" not in str(info.value)


def _capture_init(monkeypatch, **overrides):
    from app import utils
    from app.config import settings

    captured = {}

    def fake_init(model, model_provider, **kwargs):
        captured.update(model=model, provider=model_provider, **kwargs)
        return object()

    monkeypatch.setattr(utils.llm, "init_chat_model", fake_init)
    for name, value in overrides.items():
        monkeypatch.setattr(settings, name, value)
    get_llm.cache_clear()
    try:
        get_llm()
    finally:
        get_llm.cache_clear()
    return captured


def test_get_llm_passes_provider_model_key_and_gateway_url(monkeypatch):
    got = _capture_init(
        monkeypatch, LLM_PROVIDER="openai", LLM_MODEL="gpt-4o",
        LLM_API_KEY="k", LLM_BASE_URL="https://gateway.example/v1",
    )
    assert got["provider"] == "openai" and got["model"] == "gpt-4o"
    assert got["api_key"] == "k"
    assert got["base_url"] == "https://gateway.example/v1"


def test_get_llm_omits_key_and_base_url_when_unset(monkeypatch):
    got = _capture_init(monkeypatch, LLM_API_KEY=None, LLM_BASE_URL=None)
    assert "api_key" not in got and "base_url" not in got
