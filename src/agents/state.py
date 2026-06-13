"""Agent state definition for the LangGraph orchestrator."""

from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class SessionMemory(TypedDict, total=False):
    """Sub-structure for session-level user memory."""

    name: str
    budget: float
    viewed_products: list[str]
    active_order: str | None


class PendingUserData(TypedDict, total=False):
    """Accumulates partial registration data across conversation turns."""

    name: str
    email: str
    id_number: str
    phone: str


class AgentState(TypedDict, total=False):
    """Central state shared across all graph nodes.

    Uses LangGraph's Annotated channel types for proper state merging.
    - messages: uses add_messages reducer for automatic append behavior
    - Other fields: last-write-wins (default LangGraph behavior)
    """

    messages: Annotated[list, add_messages]
    user_id: str
    user_context: dict
    intent: str
    session_memory: SessionMemory
    turn_count: int
    pending_user_data: PendingUserData
    summary: str
    _tool_iterations: int
