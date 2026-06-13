"""Conversator node — core logic for contextual LLM response generation."""

import json

from langchain_core.messages import SystemMessage

from src.agents.llm.config import get_llm
from src.agents.nodes.conversator.prompts import SYSTEM_PROMPT
from src.agents.state import AgentState


async def conversator_node(state: AgentState) -> dict:
    """Generates a contextual response using the configured LLM.

    Builds a prompt with system instructions, user context, and conversation
    history, then invokes the LLM and returns the AI message.
    """
    messages = state.get("messages", [])
    user_context = state.get("user_context", {})

    # Build system message with user context
    context_str = (
        json.dumps(user_context, ensure_ascii=False) if user_context else "No disponible"
    )
    system_msg = SystemMessage(content=SYSTEM_PROMPT.format(user_context=context_str))

    # Compose full message list: system + conversation history
    llm_messages = [system_msg] + list(messages)

    # Invoke LLM
    llm = get_llm()
    ai_response = await llm.ainvoke(llm_messages)

    return {"messages": [ai_response]}
