"""Servicio del módulo chat.

Contiene la lógica de negocio para procesar mensajes y generar respuestas
invocando el grafo del agente LangGraph a través del AgentRuntime.
"""

import uuid
from datetime import datetime, timezone

from langchain_core.messages import HumanMessage

from src.agents.runtime import AgentRuntime
from src.api.modules.chat.schemas import MessageRequest, MessageResponse
from src.core.logging import get_logger

logger = get_logger(__name__)


class ChatService:
    """Servicio que gestiona la lógica de conversación mediante el agente."""

    async def process_message(
        self, runtime: AgentRuntime, chat_id: str, message: MessageRequest
    ) -> MessageResponse:
        """Procesa un mensaje del usuario invocando el grafo del agente.

        Args:
            runtime: AgentRuntime inicializado con checkpointer.
            chat_id: Identificador de la conversación (UUID), usado como thread_id.
            message: Mensaje enviado por el usuario.

        Returns:
            MessageResponse con la respuesta del agente.
        """
        try:
            logger.debug("Invocando grafo para chat_id=%s", chat_id)

            result = await runtime.ainvoke(
                {"messages": [HumanMessage(content=message.content)]},
                thread_id=chat_id,
            )

            # Extract last AI message from the result
            last_message = result["messages"][-1]
            agent_content = last_message.content

            logger.debug("Respuesta del agente obtenida para chat_id=%s", chat_id)

        except Exception:
            logger.exception("Error procesando mensaje para chat_id=%s", chat_id)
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
