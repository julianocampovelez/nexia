"""Memory manager — decides when to summarize and trims tokens.

Strategy (hybrid):
1. If message count > SUMMARIZATION_THRESHOLD:
   - Summarize older messages (everything before RECENT_MESSAGES_TO_KEEP)
   - Keep summary as a SystemMessage + recent messages
2. Always trim the final message list to MAX_CONTEXT_TOKENS before sending to LLM.

This ensures:
- Long conversations don't exceed context window
- Recent context is always preserved verbatim
- Older context is condensed but not lost
"""

from __future__ import annotations

from langchain_core.messages import BaseMessage, SystemMessage, trim_messages

from src.agents.memory.config import (
    MAX_CONTEXT_TOKENS,
    RECENT_MESSAGES_TO_KEEP,
    SUMMARIZATION_THRESHOLD,
)
from src.agents.memory.summarizer import summarize_conversation


def should_summarize(messages: list[BaseMessage]) -> bool:
    """Returns True if the conversation has grown enough to warrant summarization."""
    return len(messages) > SUMMARIZATION_THRESHOLD


async def prepare_messages_for_llm(
    messages: list[BaseMessage],
    system_message: SystemMessage,
    existing_summary: str = "",
) -> tuple[list[BaseMessage], str]:
    """Prepares the message list for LLM invocation with memory management.

    Applies summarization if needed, then trims by token count.

    Args:
        messages: Full conversation history from state.
        system_message: The system prompt to prepend.
        existing_summary: Previously generated summary (if any).

    Returns:
        Tuple of (messages_for_llm, updated_summary).
        - messages_for_llm: trimmed list ready for the LLM
        - updated_summary: new or existing summary string
    """
    summary = existing_summary

    # Step 1: Summarize if conversation is too long
    if should_summarize(messages):
        # Split: older messages to summarize vs recent to keep
        older_messages = messages[:-RECENT_MESSAGES_TO_KEEP]
        recent_messages = messages[-RECENT_MESSAGES_TO_KEEP:]

        # Generate summary of older messages
        summary = await summarize_conversation(older_messages)

        # Build context: system + summary + recent
        summary_msg = SystemMessage(
            content=f"Resumen de la conversación anterior:\n{summary}"
        )
        llm_messages = [system_message, summary_msg] + list(recent_messages)
    else:
        # No summarization needed — use all messages
        if summary:
            summary_msg = SystemMessage(
                content=f"Resumen de la conversación anterior:\n{summary}"
            )
            llm_messages = [system_message, summary_msg] + list(messages)
        else:
            llm_messages = [system_message] + list(messages)

    # Step 2: Trim by token count to stay within context window
    trimmed = trim_messages(
        llm_messages,
        max_tokens=MAX_CONTEXT_TOKENS,
        token_counter=len,  # fallback: character-based approximation
        strategy="last",
        start_on="human",
        include_system=True,
    )

    return trimmed, summary
