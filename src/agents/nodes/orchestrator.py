"""Orchestrator node — entry point of the agent graph."""

from langgraph.graph import END

from src.agents.state import AgentState

MAX_TURNS = 20


async def orchestrator_node(state: AgentState) -> dict:
    """Routes based on user identification state. Increments turn counter."""
    turn_count = state.get("turn_count", 0) + 1
    return {"turn_count": turn_count}


def route_from_orchestrator(state: AgentState) -> str:
    """Determines the next node based on user identification state.

    Routing logic:
    - turn_count > MAX_TURNS → END (conversation limit reached)
    - pending_user_data exists → "user_resolver" (continue registration)
    - user_context exists → "customer_assistant" (user is identified)
    - otherwise → "user_resolver" (start identification)
    """
    if state.get("turn_count", 0) > MAX_TURNS:
        return END
    if state.get("pending_user_data"):
        return "user_resolver"
    if state.get("user_context"):
        return "customer_assistant"
    return "user_resolver"
