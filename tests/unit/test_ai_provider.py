import httpx
import pytest
from pydantic import SecretStr

from app.agents.providers import (
    AIProviderAuthenticationError,
    AIProviderConfigurationError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    AnalysisOperation,
    OpenAICompatibleProvider,
)
from app.core.config import AIProviderName, Settings, settings
from app.services.dependencies import get_ai_provider


def test_settings_load_groq_configuration_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("AI_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setenv("AI_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("AI_TIMEOUT", "60")
    monkeypatch.setenv("AI_API_KEY", "test-groq-key")

    configured = Settings(_env_file=None)

    assert configured.ai_provider is AIProviderName.OPENAI
    assert configured.ai_model == "openai/gpt-oss-120b"
    assert configured.ai_base_url == "https://api.groq.com/openai/v1"
    assert configured.ai_timeout == 60
    assert configured.ai_api_key.get_secret_value() == "test-groq-key"


def test_openai_compatible_provider_uses_chat_completions(monkeypatch) -> None:
    captured_request: dict[str, object] = {}

    def fake_post(url: str, **kwargs: object) -> httpx.Response:
        captured_request["url"] = url
        captured_request.update(kwargs)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"summary":"ok"}'}}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr("app.agents.providers.httpx.post", fake_post)
    provider = OpenAICompatibleProvider(
        api_key="test-key",
        base_url="https://provider.example/v1/",
        timeout=4.0,
    )

    result = provider.generate(
        operation=AnalysisOperation.QUALITY,
        model="test-model",
        system_prompt="system",
        user_prompt="user",
    )

    assert result == '{"summary":"ok"}'
    assert captured_request["url"] == "https://provider.example/v1/chat/completions"
    assert captured_request["headers"] == {"Authorization": "Bearer test-key"}
    request_body = captured_request["json"]
    assert isinstance(request_body, dict)
    assert request_body["model"] == "test-model"
    assert request_body["response_format"] == {"type": "json_object"}
    assert request_body["messages"] == [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "user"},
    ]
    assert captured_request["timeout"] == 4.0


@pytest.mark.parametrize(
    ("status_code", "error_type"),
    [
        (401, AIProviderAuthenticationError),
        (429, AIProviderRateLimitError),
    ],
)
def test_openai_compatible_provider_maps_authentication_and_rate_limit_errors(
    monkeypatch, status_code: int, error_type: type[Exception]
) -> None:
    def failed_request(url: str, **kwargs: object) -> httpx.Response:
        return httpx.Response(
            status_code,
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr("app.agents.providers.httpx.post", failed_request)
    provider = OpenAICompatibleProvider("key", "https://provider.example/v1", 1.0)

    with pytest.raises(error_type):
        provider.generate(
            operation=AnalysisOperation.QUALITY,
            model="test-model",
            system_prompt="system",
            user_prompt="user",
        )


def test_openai_compatible_provider_maps_timeout(monkeypatch) -> None:
    def timeout(*args: object, **kwargs: object) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr("app.agents.providers.httpx.post", timeout)
    provider = OpenAICompatibleProvider("key", "https://provider.example/v1", 1.0)

    with pytest.raises(AIProviderTimeoutError):
        provider.generate(
            operation=AnalysisOperation.QUALITY,
            model="test-model",
            system_prompt="system",
            user_prompt="user",
        )


def test_openai_compatible_provider_maps_connection_error(monkeypatch) -> None:
    def connection_error(url: str, **kwargs: object) -> httpx.Response:
        raise httpx.ConnectError(
            "connection failed",
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr("app.agents.providers.httpx.post", connection_error)
    provider = OpenAICompatibleProvider("key", "https://provider.example/v1", 1.0)

    with pytest.raises(AIProviderUnavailableError):
        provider.generate(
            operation=AnalysisOperation.QUALITY,
            model="test-model",
            system_prompt="system",
            user_prompt="user",
        )


def test_openai_compatible_provider_maps_service_unavailable(monkeypatch) -> None:
    def unavailable(url: str, **kwargs: object) -> httpx.Response:
        return httpx.Response(
            503,
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr("app.agents.providers.httpx.post", unavailable)
    provider = OpenAICompatibleProvider("key", "https://provider.example/v1", 1.0)

    with pytest.raises(AIProviderUnavailableError):
        provider.generate(
            operation=AnalysisOperation.QUALITY,
            model="test-model",
            system_prompt="system",
            user_prompt="user",
        )


def test_provider_factory_requires_a_key_for_real_provider(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ai_provider", AIProviderName.OPENAI_COMPATIBLE)
    monkeypatch.setattr(settings, "ai_api_key", SecretStr(""))

    with pytest.raises(AIProviderConfigurationError):
        get_ai_provider()


def test_simulated_provider_is_selected_only_when_configured(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ai_provider", AIProviderName.SIMULATED)

    provider = get_ai_provider()

    assert provider.is_simulated is True
