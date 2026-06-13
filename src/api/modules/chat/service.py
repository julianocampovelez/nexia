"""Chat module service.

Contains the business logic to process messages and generate responses
by invoking the LangGraph agent graph through the AgentRuntime.
"""

import uuid
from datetime import datetime, timezone

from langchain_core.messages import HumanMessage

from src.agents.runtime import AgentRuntime
from src.api.modules.chat.schemas import MessageRequest, MessageResponse
from src.core.logging import get_logger

logger = get_logger(__name__)


class ChatService:
    """Service that manages conversation logic through the agent."""

    async def process_message(
        self, runtime: AgentRuntime, chat_id: str, message: MessageRequest
    ) -> MessageResponse:
        """Processes a user message by invoking the agent graph.

        Args:
            runtime: AgentRuntime initialized with checkpointer.
            chat_id: Conversation identifier (UUID), used as thread_id.
            message: Message sent by the user.

        Returns:
            MessageResponse with the agent's response.
        """
        try:
            logger.debug("Invoking graph for chat_id=%s", chat_id)

            result = await runtime.ainvoke(
                {"messages": [HumanMessage(content=message.content)]},
                thread_id=chat_id,
            )

            # Extract last AI message from the result
            last_message = result["messages"][-1]
            agent_content = last_message.content

            logger.debug("Agent response obtained for chat_id=%s", chat_id)

        except Exception:
            logger.exception("Error processing message for chat_id=%s", chat_id)
            agent_content = (
                "Lo siento, ocurrió un error procesando tu mensaje. "
                "Por favor intenta de nuevo."
            )

        return MessageResponse(
            id=str(uuid.uuid4()),
            content=agent_content,
            sender="agent",
            timestamp=datetime.now(timezone.utc),
        )


chat_service = ChatService()
