import logging
from typing import Any

from pydantic import TypeAdapter, ValidationError

from app.agents.decision_engine import (
    DecisionEngine,
    DecisionEngineError,
)
from app.models.agent import (
    AgentActionType,
    AgentObservation,
    AgentState,
    AgentStatus,
    AgentStep,
)
from app.tools.registry import ToolRegistry


logger = logging.getLogger(__name__)

json_adapter = TypeAdapter(Any)


class AgentOrchestrator:

    def __init__(
        self,
        decision_engine: DecisionEngine,
        tool_registry: ToolRegistry,
    ):

        self.decision_engine = decision_engine
        self.tool_registry = tool_registry

    def run(
        self,
        state: AgentState,
    ) -> AgentState:

        if state.status != AgentStatus.PENDING:
            raise ValueError(
                "Only pending agent states can be started."
            )

        state.status = AgentStatus.RUNNING

        tool_schemas = self.tool_registry.get_schemas()

        while len(state.steps) < state.max_steps:

            try:

                action = self.decision_engine.decide(
                    state=state,
                    tool_schemas=tool_schemas,
                )

            except Exception:

                logger.exception(
                    "Agent decision failed."
                )

                state.status = AgentStatus.FAILED

                state.error = (
                    "Failed to generate the next agent action."
                )

                return state

            step = AgentStep(
                step_number=len(state.steps) + 1,
                action=action,
            )

            if (
                action.action_type
                == AgentActionType.FINAL_ANSWER
            ):

                state.steps.append(step)

                state.final_answer = action.final_answer

                state.status = AgentStatus.COMPLETED

                return state

            if (
                action.action_type
                == AgentActionType.TOOL_CALL
            ):

                observation = self._execute_tool(
                    state=state,
                    tool_name=action.tool_name,
                    arguments=action.arguments,
                )

                step.observation = observation

                state.steps.append(step)

        state.status = AgentStatus.MAX_STEPS_REACHED

        state.error = (
            "Maximum agent steps reached "
            "before a final answer was generated."
        )

        return state

    def _execute_tool(
        self,
        state: AgentState,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> AgentObservation:

        safe_arguments = dict(arguments)

        # Always enforce the selected repository.
        safe_arguments["repository_id"] = (
            state.repository_id
        )

        try:

            result = self.tool_registry.execute(
                name=tool_name,
                **safe_arguments,
            )

            serialized_result = json_adapter.dump_python(
                result,
                mode="json",
            )

            return AgentObservation(
                tool_name=tool_name,
                arguments=safe_arguments,
                result=serialized_result,
                success=True,
            )

        except KeyError:

            return AgentObservation(
                tool_name=tool_name,
                arguments=safe_arguments,
                error="Requested tool or required data not found.",
                success=False,
            )

        except ValidationError:

            return AgentObservation(
                tool_name=tool_name,
                arguments=safe_arguments,
                error="Invalid tool arguments.",
                success=False,
            )

        except Exception:

            logger.exception(
                "Agent tool execution failed: %s",
                tool_name,
            )

            return AgentObservation(
                tool_name=tool_name,
                arguments=safe_arguments,
                error="Tool execution failed.",
                success=False,
            )