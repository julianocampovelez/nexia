"""Agent module entry point.

Assembles the StateGraph and provides runtime factory for the service layer.
"""

from __future__ import annotations

from langgraph.graph import END, StateGraph

from src.agents.nodes.customer_assistant import customer_assistant_node
from src.agents.nodes.orchestrator import orchestrator_node, route_from_orchestrator
from src.agents.nodes.user_resolver import user_resolver_node
from src.agents.runtime import AgentRuntime
from src.agents.state import AgentState
from src.core.adapters.checkpointers import close_async_checkpointer, get_async_checkpointer


def make_graph() -> StateGraph:
    """Builds and returns the uncompiled LangGraph StateGraph.

    Graph structure:
    - Entry: orchestrator (increments turn_count)
    - Conditional routing from orchestrator:
      - "user_resolver": if pending data or no user_context
      - "customer_assistant": if user is identified
      - END: if turn limit exceeded
    - Both user_resolver and customer_assistant terminate to END after execution

    Returns:
        StateGraph builder (not compiled). Call .compile() to get
        the executable graph.
    """
    builder = StateGraph(AgentState)

    builder.add_node("orchestrator", orchestrator_node)
    builder.add_node("user_resolver", user_resolver_node)
    builder.add_node("customer_assistant", customer_assistant_node)

    builder.set_entry_point("orchestrator")

    builder.add_conditional_edges(
        "orchestrator",
        route_from_orchestrator,
        {
            "user_resolver": "user_resolver",
            "customer_assistant": "customer_assistant",
            END: END,
        },
    )

    builder.add_edge("user_resolver", END)
    builder.add_edge("customer_assistant", END)

    return builder


def make_compiled_graph():
    """Returns a compiled graph without checkpointer (for dev server / inspection)."""
    return make_graph().compile()


async def create_runtime() -> AgentRuntime:
    """Creates an AgentRuntime with checkpointer for stateful conversations.

    The runtime holds a compiled graph with SQLite checkpointing and exposes
    a close() method to release shared resources on shutdown.
    """
    checkpointer = await get_async_checkpointer()
    graph = make_graph().compile(checkpointer=checkpointer)
    return AgentRuntime(graph=graph, close_callback=close_async_checkpointer)
