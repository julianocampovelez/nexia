"""Customer Assistant node — ReAct agent with tool calling and memory management.

Uses the LangGraph prebuilt ToolNode pattern with summarization + token trimming:
1. Prepare messages (summarize old context if needed, trim tokens)
2. LLM decides if it needs a tool call
3. If tool call → execute tool → feed result back to LLM
4. If no tool call → return final response with updated summary

This loop continues until the LLM produces a response without tool calls.
"""

import json

from langchain_core.messages import SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from src.agents.llm.config import get_llm
from src.agents.memory import prepare_messages_for_llm
from src.agents.nodes.customer_assistant.prompts import SYSTEM_PROMPT
from src.agents.nodes.customer_assistant.tools import CUSTOMER_ASSISTANT_TOOLS
from src.agents.state import AgentState


def _build_system_message(state: AgentState) -> SystemMessage:
    """Builds the system message with user context injected."""
    user_context = state.get("user_context", {})
    context_str = (
        json.dumps(user_context, ensure_ascii=False) if user_context else "No disponible"
    )
    return SystemMessage(content=SYSTEM_PROMPT.format(user_context=context_str))


async def _agent_step(state: AgentState) -> dict:
    """LLM reasoning step with memory management.

    Applies summarization + token trimming before invoking the LLM.
    Persists the updated summary in state.
    """
    llm = get_llm()
    llm_with_tools = llm.bind_tools(CUSTOMER_ASSISTANT_TOOLS)

    messages = state.get("messages", [])
    existing_summary = state.get("summary", "")
    system_msg = _build_system_message(state)

    # Apply memory management: summarize old messages + trim tokens
    llm_messages, updated_summary = await prepare_messages_for_llm(
        messages=messages,
        system_message=system_msg,
        existing_summary=existing_summary,
    )

    response = await llm_with_tools.ainvoke(llm_messages)

    result: dict = {"messages": [response]}
    # Persist summary if it was generated/updated
    if updated_summary != existing_summary:
        result["summary"] = updated_summary

    return result


def _should_continue(state: AgentState) -> str:
    """Routes based on whether the last message has tool calls."""
    messages = state.get("messages", [])
    if not messages:
        return END

    last_message = messages[-1]

    # If the LLM made tool calls, route to tool execution
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"

    return END


def _build_customer_assistant_graph() -> StateGraph:
    """Builds the internal ReAct subgraph for the customer assistant.

    Graph flow:
        agent_step → (has tool calls?) → tools → agent_step → ...
                   → (no tool calls?)  → END
    """
    builder = StateGraph(AgentState)

    # Nodes
    builder.add_node("agent", _agent_step)
    builder.add_node("tools", ToolNode(CUSTOMER_ASSISTANT_TOOLS))

    # Entry
    builder.set_entry_point("agent")

    # Edges
    builder.add_conditional_edges("agent", _should_continue, {"tools": "tools", END: END})
    builder.add_edge("tools", "agent")

    return builder


# Pre-compiled subgraph (stateless — checkpointer managed by parent graph)
_customer_assistant_graph = _build_customer_assistant_graph().compile()


async def customer_assistant_node(state: AgentState) -> dict:
    """Entry point for the customer assistant node.

    Executes the internal ReAct tool-calling loop and returns
    the final messages and updated summary.
    """
    result = await _customer_assistant_graph.ainvoke(state)

    output: dict = {"messages": result.get("messages", [])}

    # Propagate summary if it was updated during the subgraph execution
    if "summary" in result:
        output["summary"] = result["summary"]

    return output
