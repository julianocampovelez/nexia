"""Conversation summarizer — condenses old messages into a summary."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from src.agents.llm.config import get_llm

SUMMARIZATION_PROMPT = """Eres un asistente que resume conversaciones previas de forma concisa.

Resume la siguiente conversación manteniendo:
- Los datos clave del usuario (nombre, preferencias, presupuesto mencionado)
- Los productos consultados o recomendados
- Las decisiones tomadas o pendientes
- El contexto relevante para continuar la conversación

Sé breve y directo. Máximo 3-4 oraciones.
"""


async def summarize_conversation(messages: list[BaseMessage]) -> str:
    """Summarizes a list of messages into a concise text.

    Args:
        messages: The older messages to summarize.

    Returns:
        A concise summary string capturing key context.
    """
    if not messages:
        return ""

    # Format messages for the summarizer
    conversation_text = "\n".join(
        f"{'Usuario' if isinstance(m, HumanMessage) else 'Agente'}: {m.content}"
        for m in messages
        if hasattr(m, "content") and m.content
    )

    llm = get_llm()
    response = await llm.ainvoke([
        SystemMessage(content=SUMMARIZATION_PROMPT),
        HumanMessage(content=f"Conversación a resumir:\n\n{conversation_text}"),
    ])

    return response.content
