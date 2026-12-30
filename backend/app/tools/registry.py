from typing import Any

from app.tools.base import DeveloperTool

class ToolRegistry:

    def __init__(self):
        self._tools: dict[str, DeveloperTool] = {}

    def register(
        self,
        tool: DeveloperTool,
    ) -> None:

        if not tool.name.strip():
            raise ValueError(
                "Tool name cannot be empty."
            )

        if tool.name in self._tools:
            raise ValueError(
                f"Tool already registered: {tool.name}"
            )

        self._tools[tool.name] = tool

    def get(
        self,
        name: str,
    ) -> DeveloperTool:

        if name not in self._tools:
            raise KeyError(
                f"Tool not found: {name}"
            )

        return self._tools[name]

    def list_tools(self) -> list[str]:

        return list(self._tools.keys())

    def get_schemas(self) -> list[dict[str, Any]]:

        return [
            tool.get_schema()
            for tool in self._tools.values()
        ]

    def execute(
        self,
        name: str,
        /,
        **kwargs: Any,
    ) -> Any:

        tool = self.get(name)

        return tool.run(**kwargs)