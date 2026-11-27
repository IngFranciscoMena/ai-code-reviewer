import json
from enum import Enum
from typing import Protocol

import httpx


class AnalysisOperation(str, Enum):
    QUALITY = "quality"
    SECURITY = "security"
    REFACTOR = "refactor"
    DOCUMENTATION = "documentation"


class AIProviderError(Exception):
    status_code = 502
    public_detail = "The AI provider could not complete the request."


class AIProviderConfigurationError(AIProviderError):
    status_code = 503
    public_detail = "The AI provider is not configured."


class AIProviderUnavailableError(AIProviderError):
    status_code = 503
    public_detail = "The AI provider is temporarily unavailable."


class AIProviderAuthenticationError(AIProviderError):
    status_code = 502
    public_detail = "The AI provider rejected the configured credentials."


class AIProviderRateLimitError(AIProviderError):
    status_code = 503
    public_detail = "The AI provider rate limit has been reached. Try again later."


class AIProviderTimeoutError(AIProviderError):
    status_code = 504
    public_detail = "The AI provider request timed out."


class AIResponseFormatError(AIProviderError):
    status_code = 502
    public_detail = "The AI provider returned an invalid response."


class AIProvider(Protocol):
    is_simulated: bool

    def generate(
        self,
        *,
        operation: AnalysisOperation,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> str: ...


class OpenAICompatibleProvider:
    is_simulated = False

    def __init__(self, api_key: str, base_url: str, timeout: float) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    def generate(
        self,
        *,
        operation: AnalysisOperation,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        url = f"{self._base_url}/chat/completions"
        try:
            response = httpx.post(
                url,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=self._timeout,
            )
            response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AIProviderTimeoutError from exc
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 401:
                raise AIProviderAuthenticationError from exc
            if exc.response.status_code == 429:
                raise AIProviderRateLimitError from exc
            if exc.response.status_code >= 500:
                raise AIProviderUnavailableError from exc
            raise AIProviderError from exc
        except httpx.RequestError as exc:
            raise AIProviderUnavailableError from exc

        try:
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise AIResponseFormatError from exc

        if not isinstance(content, str) or not content.strip():
            raise AIResponseFormatError
        return content


class SimulatedAIProvider:
    is_simulated = True

    def generate(
        self,
        *,
        operation: AnalysisOperation,
        model: str,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        summaries = {
            AnalysisOperation.QUALITY: {
                "summary": "Simulated demo: no real quality analysis was performed.",
                "findings": [],
            },
            AnalysisOperation.SECURITY: {
                "summary": "Simulated demo: no real security analysis was performed.",
                "findings": [],
            },
            AnalysisOperation.REFACTOR: {
                "summary": "Simulated demo: no real refactoring analysis was performed.",
                "suggestions": [],
            },
            AnalysisOperation.DOCUMENTATION: {
                "documentation": "Simulated demo: no real documentation was generated.",
            },
        }
        result = {
            **summaries[operation],
            "skills_applied": [],
            "simulated": True,
        }
        return json.dumps(result)
