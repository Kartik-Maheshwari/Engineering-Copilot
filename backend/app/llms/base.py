from abc import ABC, abstractmethod

from app.models.llm import LLMResponse
from app.models.prompt import RAGPrompt

class LLMProvider(ABC):

    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        pass

    @abstractmethod
    def generate(
        self,
        prompt: RAGPrompt,
    ) -> LLMResponse:
        pass