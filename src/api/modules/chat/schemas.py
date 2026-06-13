"""Schemas del módulo chat.

Estos schemas mantienen consistencia con los tipos del frontend:
- ChatMessage (frontend) ↔ MessageRequest/MessageResponse (backend)
- sender: 'user' | 'agent'
- id: UUID generado por el frontend
- content: string (sin límite máximo)
- timestamp: ISO 8601 datetime
"""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class SenderType(str, Enum):
    """Tipo de remitente del mensaje."""

    USER = "user"
    AGENT = "agent"


class MessageRequest(BaseModel):
    """Esquema de entrada: mensaje enviado por el frontend.

    Corresponde al ChatMessage del frontend con sender='user'.
    El id es un UUID generado por el frontend.
    """

    id: str = Field(
        ...,
        description="Identificador único del mensaje (UUID generado por el frontend)",
        min_length=1,
    )
    content: str = Field(
        ...,
        description="Contenido del mensaje del usuario",
        min_length=1,
    )
    sender: Literal["user"] = Field(
        default="user",
        description="Remitente del mensaje (siempre 'user' en el request)",
    )
    timestamp: datetime = Field(
        ...,
        description="Fecha y hora del mensaje en formato ISO 8601",
    )


class MessageResponse(BaseModel):
    """Esquema de salida: respuesta del agente.

    Corresponde al ChatMessage del frontend con sender='agent'.
    """

    id: str = Field(
        ...,
        description="Identificador único del mensaje de respuesta",
    )
    content: str = Field(
        ...,
        description="Contenido de la respuesta del agente",
    )
    sender: Literal["agent"] = Field(
        default="agent",
        description="Remitente de la respuesta (siempre 'agent')",
    )
    timestamp: datetime = Field(
        ...,
        description="Fecha y hora de la respuesta en formato ISO 8601",
    )


class ChatResponse(BaseModel):
    """Respuesta completa del endpoint de chat."""

    message: MessageResponse = Field(
        ...,
        description="Mensaje de respuesta del agente",
    )


class ErrorResponse(BaseModel):
    """Respuesta de error estándar."""

    detail: str = Field(..., description="Descripción del error")
