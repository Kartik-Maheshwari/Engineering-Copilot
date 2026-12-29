from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel


class DeveloperTool(ABC):

    name: str
    description: str
    input_model: type[BaseModel]

    @abstractmethod
    def execute(
        self,
        **kwargs: Any,
    ) -> Any:
        """Execute the developer tool."""
        raise NotImplementedError

    def run(
        self,
        **kwargs: Any,
    ) -> Any:
        """Validate inputs before executing the tool."""

        validated_input = self.input_model.model_validate(
            kwargs
        )

        return self.execute(
            **validated_input.model_dump()
        )

    def get_schema(self) -> dict[str, Any]:
        """Return the tool definition for agent discovery."""

        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.input_model.model_json_schema(),
        }