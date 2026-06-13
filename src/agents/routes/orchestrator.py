"""Routing logic from the orchestrator node."""

from langgraph.graph import END

from src.agents.state import AgentState


def route_from_orchestrator(state: AgentState) -> str:
    """Determines the next node based on user identification state.

    Routing logic:
    - pending_user_data exists → "user_resolver" (continue registration)
    - user_context exists → "customer_assistant" (user is identified)
    - otherwise → "user_resolver" (start identification)
    """
    if state.get("pending_user_data"):
        return "user_resolver"
    if state.get("user_context"):
        return "customer_assistant"
    return "user_resolver"
