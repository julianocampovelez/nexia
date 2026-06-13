"""Customer Assistant node — ReAct agent with tool calling and memory management.

Uses the LangGraph prebuilt ToolNode pattern with summarization + token trimming:
1. Prepare messages (summarize old context if needed, trim tokens)
2. LLM decides if it needs a tool call
3. If tool call → execute tool → feed result back to LLM
4. If no tool call → return final response with updated summary

The tool-calling loop is limited by MAX_TOOL_ITERATIONS to prevent runaway loops.
"""

import json

from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from src.agents.config import get_node_config
from src.agents.llm.config import get_llm
from src.agents.memory import prepare_messages_for_llm
from src.agents.nodes.customer_assistant.prompts import SYSTEM_PROMPT
from src.agents.nodes.customer_assistant.tools import CUSTOMER_ASSISTANT_TOOLS
from src.agents.state import AgentState
from src.core.db.messages import EscalationRepository

# Maximum number of tool call iterations before forcing a response.
# Each iteration = 1 agent step + 1 tool execution. So 10 = up to 10 tool calls.
MAX_TOOL_ITERATIONS = 10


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
    Persists the updated summary in state. Tracks tool iterations for this request.
    """
    llm = get_llm(get_node_config("customer_assistant"))
    llm_with_tools = llm.bind_tools(CUSTOMER_ASSISTANT_TOOLS)

    messages = state.get("messages", [])
    existing_summary = state.get("summary", "")
    system_msg = _build_system_message(state)

    # Track tool iterations within this subgraph invocation
    tool_iterations = state.get("_tool_iterations", 0)

    # Apply memory management: summarize old messages + trim tokens
    llm_messages, updated_summary = await prepare_messages_for_llm(
        messages=messages,
        system_message=system_msg,
        existing_summary=existing_summary,
    )

    response = await llm_with_tools.ainvoke(llm_messages)

    result: dict = {"messages": [response], "_tool_iterations": tool_iterations + 1}
    if updated_summary != existing_summary:
        result["summary"] = updated_summary

    return result


def _should_continue(state: AgentState) -> str:
    """Routes based on whether the last message has tool calls and iteration count."""
    messages = state.get("messages", [])
    if not messages:
        return END

    last_message = messages[-1]

    # If the LLM made tool calls, route to tool execution
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        # Check per-invocation iteration counter
        tool_iterations = state.get("_tool_iterations", 0)
        if tool_iterations >= MAX_TOOL_ITERATIONS:
            return "escalate"
        return "tools"

    return END


_escalation_repo = EscalationRepository()


async def _auto_escalate(state: AgentState) -> dict:
    """Auto-escalates when the tool iteration limit is reached.

    Also injects ToolMessage responses for any pending tool_calls to satisfy
    the OpenAI API contract (every tool_call must have a response).
    """
    user_context = state.get("user_context", {})
    customer_id = user_context.get("customer_id", user_context.get("id", "unknown"))
    customer_name = user_context.get("name", "Cliente")
    phone = user_context.get("phone", "")
    messages = state.get("messages", [])

    # Inject ToolMessage for any pending tool_calls in the last AI message
    pending_tool_responses: list = []
    if messages:
        last_msg = messages[-1]
        if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
            for tc in last_msg.tool_calls:
                pending_tool_responses.append(
                    ToolMessage(
                        content="[Escalado a asesor humano — herramienta no ejecutada]",
                        tool_call_id=tc["id"],
                    )
                )

    escalation = _escalation_repo.create_escalation(
        customer_id=customer_id,
        customer_name=customer_name,
        reason="Escalación automática: límite de intentos alcanzado",
        conversation_summary="El asistente virtual agotó las herramientas disponibles sin resolver la consulta del cliente.",
        phone=phone,
    )

    return {
        "messages": pending_tool_responses + [
            AIMessage(
                content=(
                    f"He intentado ayudarte de varias formas pero no he podido resolver tu consulta completamente.\n\n"
                    f"He registrado un ticket (**{escalation['ticket_number']}**) para que un asesor de nuestro equipo "
                    f"se comunique contigo y te brinde atención personalizada.\n\n"
                    "Un asesor se pondrá en contacto contigo pronto. "
                    "¿Hay algo más en lo que pueda asistirte mientras tanto?"
                )
            )
        ]
    }


def _build_customer_assistant_graph() -> StateGraph:
    """Builds the internal ReAct subgraph for the customer assistant.

    Graph flow:
        agent_step → (has tool calls and under limit?) → tools → agent_step → ...
                   → (no tool calls or limit reached?)  → END
                   → (limit reached?) → escalate → END
    """
    builder = StateGraph(AgentState)

    builder.add_node("agent", _agent_step)
    builder.add_node("tools", ToolNode(CUSTOMER_ASSISTANT_TOOLS))
    builder.add_node("escalate", _auto_escalate)

    builder.set_entry_point("agent")

    builder.add_conditional_edges(
        "agent", _should_continue, {"tools": "tools", "escalate": "escalate", END: END}
    )
    builder.add_edge("tools", "agent")
    builder.add_edge("escalate", END)

    return builder


# Pre-compiled subgraph (stateless — checkpointer managed by parent graph)
_customer_assistant_graph = _build_customer_assistant_graph().compile()


async def customer_assistant_node(state: AgentState) -> dict:
    """Entry point for the customer assistant node.

    Executes the internal ReAct tool-calling loop (max MAX_TOOL_ITERATIONS per request)
    and returns the final messages and updated summary.
    """
    # Reset tool iteration counter for this invocation
    invocation_state = {**state, "_tool_iterations": 0}
    result = await _customer_assistant_graph.ainvoke(invocation_state)

    output: dict = {"messages": result.get("messages", [])}

    if "summary" in result:
        output["summary"] = result["summary"]

    return output
