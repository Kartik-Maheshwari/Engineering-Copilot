from time import perf_counter

from app.llms.base import LLMProvider
from app.models.llm import LLMResponse
from app.models.prompt import RAGPrompt

class MockLLMProvider(LLMProvider):

    def __init__(
        self,
        response_text: str = "Mock generated answer.",
    ):

        if not response_text.strip():
            raise ValueError(
                "Response text cannot be empty."
            )

        self.response_text = response_text

    @property
    def provider_name(self) -> str:

        return "mock"

    @property
    def model_name(self) -> str:

        return "mock-llm"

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

        response = self.response_text

        elapsed_time = (
            perf_counter() - start_time
        )

        return LLMResponse(
            content=response,
            provider=self.provider_name,
            model_name=self.model_name,
            latency_seconds=round(
                elapsed_time,
                6,
            ),
        )