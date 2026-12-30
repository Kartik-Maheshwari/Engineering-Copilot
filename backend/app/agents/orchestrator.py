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
from app.agents.evidence_validator import EvidenceValidator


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
        self.evidence_validator = EvidenceValidator()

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

                validation = self.evidence_validator.validate(
                    answer=action.final_answer,
                    state=state,
                    answer_type=action.answer_type,
                )

                if not validation.valid:

                    step.observation = AgentObservation(
                        tool_name="evidence_validator",
                        result={
                            "valid_citations": (
                                validation.valid_citations
                            ),
                            "invalid_citations": (
                                validation.invalid_citations
                            ),
                            "feedback": (
                                "Your final answer contains unsupported "
                                "source citations. Retrieve the missing "
                                "source evidence using available tools, "
                                "or revise the answer to remove unsupported "
                                "claims and citations. Clearly state any "
                                "remaining limitations."
                            ),
                        },
                        error="Source citation validation failed.",
                        success=False,
                    )

                    state.steps.append(step)

                    continue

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
                tool_name,
                **safe_arguments,
            )

            serialized_result = json_adapter.dump_python(
                result,
                mode="json",
            )

            # Provide explicit line numbers to the LLM.
            # Keep the original stored document unchanged.
            if (
                tool_name == "get_file"
                and isinstance(serialized_result, dict)
                and isinstance(serialized_result.get("content"), str)
            ):

                content = serialized_result["content"]
                lines = content.splitlines()

                serialized_result["start_line"] = 1
                serialized_result["end_line"] = len(lines)

                serialized_result["content"] = "\n".join(
                    f"{line_number} | {line}"
                    for line_number, line in enumerate(lines, start=1)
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