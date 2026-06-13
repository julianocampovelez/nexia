"""Tests para los schemas del módulo chat."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.api.modules.chat.schemas import (
    ChatResponse,
    ErrorResponse,
    MessageRequest,
    MessageResponse,
)


class TestMessageRequest:
    """Validación del schema de entrada del mensaje."""

    def test_valid_message(self):
        """Acepta un mensaje válido con todos los campos."""
        msg = MessageRequest(
            id="msg-123",
            content="Hola, necesito ayuda",
            sender="user",
            timestamp=datetime(2024, 6, 15, 10, 30, tzinfo=timezone.utc),
        )
        assert msg.id == "msg-123"
        assert msg.content == "Hola, necesito ayuda"
        assert msg.sender == "user"

    def test_sender_defaults_to_user(self):
        """El campo sender tiene valor por defecto 'user'."""
        msg = MessageRequest(
            id="msg-1",
            content="Test",
            timestamp=datetime.now(timezone.utc),
        )
        assert msg.sender == "user"

    def test_rejects_empty_id(self):
        """Rechaza un id vacío."""
        with pytest.raises(ValidationError) as exc_info:
            MessageRequest(
                id="",
                content="Test",
                timestamp=datetime.now(timezone.utc),
            )
        assert "id" in str(exc_info.value).lower()

    def test_rejects_empty_content(self):
        """Rechaza contenido vacío."""
        with pytest.raises(ValidationError) as exc_info:
            MessageRequest(
                id="msg-1",
                content="",
                timestamp=datetime.now(timezone.utc),
            )
        assert "content" in str(exc_info.value).lower()

    def test_rejects_invalid_sender(self):
        """Rechaza sender distinto a 'user'."""
        with pytest.raises(ValidationError):
            MessageRequest(
                id="msg-1",
                content="Test",
                sender="agent",
                timestamp=datetime.now(timezone.utc),
            )

    def test_rejects_missing_timestamp(self):
        """Rechaza mensaje sin timestamp."""
        with pytest.raises(ValidationError):
            MessageRequest(
                id="msg-1",
                content="Test",
            )

    def test_accepts_iso_string_timestamp(self):
        """Acepta timestamp como string ISO 8601."""
        msg = MessageRequest(
            id="msg-1",
            content="Test",
            timestamp="2024-06-15T10:30:00Z",
        )
        assert isinstance(msg.timestamp, datetime)


class TestMessageResponse:
    """Validación del schema de respuesta del agente."""

    def test_valid_response(self):
        """Crea una respuesta válida del agente."""
        resp = MessageResponse(
            id="resp-1",
            content="Te puedo ayudar con eso",
            sender="agent",
            timestamp=datetime.now(timezone.utc),
        )
        assert resp.sender == "agent"
        assert resp.content == "Te puedo ayudar con eso"

    def test_sender_defaults_to_agent(self):
        """El campo sender tiene valor por defecto 'agent'."""
        resp = MessageResponse(
            id="resp-1",
            content="Respuesta",
            timestamp=datetime.now(timezone.utc),
        )
        assert resp.sender == "agent"

    def test_rejects_user_as_sender(self):
        """Rechaza sender='user' en la respuesta."""
        with pytest.raises(ValidationError):
            MessageResponse(
                id="resp-1",
                content="Test",
                sender="user",
                timestamp=datetime.now(timezone.utc),
            )


class TestChatResponse:
    """Validación del schema completo de respuesta."""

    def test_wraps_message_response(self):
        """Envuelve un MessageResponse correctamente."""
        inner = MessageResponse(
            id="resp-1",
            content="Hola",
            timestamp=datetime.now(timezone.utc),
        )
        response = ChatResponse(message=inner)
        assert response.message.id == "resp-1"

    def test_serializes_to_dict(self):
        """Se serializa correctamente a diccionario."""
        inner = MessageResponse(
            id="resp-1",
            content="Hola",
            timestamp=datetime(2024, 6, 15, 10, 0, tzinfo=timezone.utc),
        )
        response = ChatResponse(message=inner)
        data = response.model_dump()
        assert data["message"]["id"] == "resp-1"
        assert data["message"]["sender"] == "agent"


class TestErrorResponse:
    """Validación del schema de error."""

    def test_valid_error(self):
        """Crea un error response válido."""
        error = ErrorResponse(detail="Algo salió mal")
        assert error.detail == "Algo salió mal"

    def test_rejects_missing_detail(self):
        """Requiere el campo detail."""
        with pytest.raises(ValidationError):
            ErrorResponse()
