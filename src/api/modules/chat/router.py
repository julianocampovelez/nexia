"""Router del módulo chat.

Endpoint: POST /api/v1/chat/{id}
Recibe un mensaje del usuario y retorna la respuesta del agente.
"""

from fastapi import APIRouter, Depends, Path

from src.agents.runtime import AgentRuntime
from src.api.bootstrap.dependencies import get_orchestrator_runtime
from src.api.modules.chat.schemas import (
    ChatResponse,
    ErrorResponse,
    MessageRequest,
)
from src.api.modules.chat.service import chat_service
from src.core.logging import get_logger

logger = get_logger(__name__)

chat_router = APIRouter()


@chat_router.post(
    "/{id}",
    response_model=ChatResponse,
    summary="Enviar mensaje al agente",
    description="Recibe un mensaje del usuario dentro de una conversación y retorna la respuesta del agente.",
    responses={
        200: {"description": "Respuesta exitosa del agente"},
        422: {
            "description": "Error de validación en el cuerpo del mensaje",
            "model": ErrorResponse,
        },
    },
)
async def send_message(
    message: MessageRequest,
    id: str = Path(
        ...,
        description="Identificador único de la conversación (UUID generado por el frontend)",
        min_length=1,
    ),
    runtime: AgentRuntime = Depends(get_orchestrator_runtime),
) -> ChatResponse:
    """Procesa un mensaje del usuario y retorna la respuesta del agente."""
    logger.info("POST /chat/%s — mensaje recibido (msg_id=%s)", id, message.id)
    logger.debug("Contenido: %s", message.content[:100])

    response = await chat_service.process_message(runtime, id, message)

    logger.info("POST /chat/%s — respuesta enviada (resp_id=%s)", id, response.id)
    return ChatResponse(message=response)
