import os
from time import perf_counter

from google import genai
from google.genai import types

from app.llms.base import LLMProvider
from app.models.llm import LLMResponse
from app.models.prompt import RAGPrompt

class GeminiProviderError(RuntimeError):
    pass

class GeminiLLMProvider(LLMProvider):

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
    ):

        self._api_key = (
            api_key or os.getenv("GEMINI_API_KEY", "")
        ).strip()

        self._model_name = (
            model_name or os.getenv("GEMINI_MODEL", "")
        ).strip()

        if not self._api_key:
            raise ValueError(
                "Gemini API key is required."
            )

        if not self._model_name:
            raise ValueError(
                "Gemini model name is required."
            )

        self.client = genai.Client(
            api_key=self._api_key,
        )

    @property
    def provider_name(self) -> str:

        return "gemini"

    @property
    def model_name(self) -> str:

        return self._model_name

    def generate(
        self,
        prompt: RAGPrompt,
    ) -> LLMResponse:

        if not prompt.system_instruction.strip():
            raise ValueError(
                "System instruction cannot be empty."
            )

        if not prompt.user_message.strip():
            raise ValueError(
                "User message cannot be empty."
            )

        start_time = perf_counter()

        try:

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt.user_message,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        prompt.system_instruction
                    ),
                ),
            )

            content = response.text

        except Exception as exc:

            raise GeminiProviderError(
                "Gemini generation failed."
            ) from exc

        elapsed_time = (
            perf_counter() - start_time
        )

        if not content or not content.strip():
            raise GeminiProviderError(
                "Gemini returned an empty response."
            )

        usage = response.usage_metadata

        return LLMResponse(
            content=content.strip(),
            provider=self.provider_name,
            model_name=self.model_name,
            input_tokens=(
                usage.prompt_token_count
                if usage is not None
                else None
            ),
            output_tokens=(
                usage.candidates_token_count
                if usage is not None
                else None
            ),
            latency_seconds=round(
                elapsed_time,
                4,
            ),
        )