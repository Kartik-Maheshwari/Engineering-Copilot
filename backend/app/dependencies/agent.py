from functools import lru_cache

from app.agents.decision_engine import DecisionEngine
from app.agents.orchestrator import AgentOrchestrator

from app.dependencies.repository import get_llm_provider
from app.dependencies.tools import get_tool_registry


@lru_cache
def get_decision_engine() -> DecisionEngine:

    return DecisionEngine(
        llm_provider=get_llm_provider(),
    )


@lru_cache
def get_agent_orchestrator() -> AgentOrchestrator:

    return AgentOrchestrator(
        decision_engine=get_decision_engine(),
        tool_registry=get_tool_registry(),
    )