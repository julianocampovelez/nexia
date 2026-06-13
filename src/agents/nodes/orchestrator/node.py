"""Orchestrator node — increments turn counter."""

from src.agents.state import AgentState


async def orchestrator_node(state: AgentState) -> dict:
    """Entry point node. Increments turn counter on each invocation."""
    turn_count = state.get("turn_count", 0) + 1
    return {"turn_count": turn_count}
