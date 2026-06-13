"""Tests de integración para el router del módulo chat."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from src.api.modules.chat.schemas import MessageResponse


class TestChatEndpoint:
    """Tests del endpoint POST /api/v1/chat/{id}."""

    @pytest.fixture(autouse=True)
    def setup(self, client, mock_runtime):
        """Configura el client y mock_runtime para cada test."""
        self.client = client
        self.mock_runtime = mock_runtime

    def _build_payload(self, **overrides):
        """Construye un payload de mensaje válido."""
        base = {
            "id": "msg-001",
            "content": "Hola",
            "sender": "user",
            "timestamp": "2024-06-15T10:30:00Z",
        }
        base.update(overrides)
        return base

    def test_send_message_success(self):
        """Retorna 200 con la respuesta del agente."""
        self.mock_runtime.graph.ainvoke.return_value = {
            "messages": [AsyncMock(content="¡Hola! ¿En qué puedo ayudarte?")]
        }

        response = self.client.post("/api/v1/chat/conv-1", json=self._build_payload())

        assert response.status_code == 200
        data = response.json()
        assert data["message"]["content"] == "¡Hola! ¿En qué puedo ayudarte?"
        assert data["message"]["sender"] == "agent"

    def test_response_has_message_structure(self):
        """La respuesta tiene la estructura ChatResponse."""
        self.mock_runtime.graph.ainvoke.return_value = {
            "messages": [AsyncMock(content="OK")]
        }

        response = self.client.post("/api/v1/chat/conv-1", json=self._build_payload())

        data = response.json()
        assert "message" in data
        assert "id" in data["message"]
        assert "content" in data["message"]
        assert "sender" in data["message"]
        assert "timestamp" in data["message"]

    def test_rejects_empty_content(self):
        """Retorna 422 si el contenido está vacío."""
        response = self.client.post(
            "/api/v1/chat/conv-1",
            json=self._build_payload(content=""),
        )

        assert response.status_code == 422

    def test_rejects_empty_message_id(self):
        """Retorna 422 si el id del mensaje está vacío."""
        response = self.client.post(
            "/api/v1/chat/conv-1",
            json=self._build_payload(id=""),
        )

        assert response.status_code == 422

    def test_rejects_missing_content(self):
        """Retorna 422 si falta el campo content."""
        payload = self._build_payload()
        del payload["content"]

        response = self.client.post("/api/v1/chat/conv-1", json=payload)

        assert response.status_code == 422

    def test_rejects_missing_timestamp(self):
        """Retorna 422 si falta el campo timestamp."""
        payload = self._build_payload()
        del payload["timestamp"]

        response = self.client.post("/api/v1/chat/conv-1", json=payload)

        assert response.status_code == 422

    def test_rejects_invalid_sender(self):
        """Retorna 422 si sender no es 'user'."""
        response = self.client.post(
            "/api/v1/chat/conv-1",
            json=self._build_payload(sender="agent"),
        )

        assert response.status_code == 422

    def test_uses_conversation_id_from_path(self):
        """Usa el id de la URL como thread_id del agente."""
        self.mock_runtime.graph.ainvoke.return_value = {
            "messages": [AsyncMock(content="OK")]
        }

        self.client.post("/api/v1/chat/mi-conv-xyz", json=self._build_payload())

        call_args = self.mock_runtime.graph.ainvoke.call_args
        config = call_args[1]["config"]
        assert config["configurable"]["thread_id"] == "mi-conv-xyz"

    def test_handles_agent_error_gracefully(self):
        """Retorna 200 con fallback si el agente falla."""
        self.mock_runtime.graph.ainvoke.side_effect = RuntimeError("Boom")

        response = self.client.post("/api/v1/chat/conv-1", json=self._build_payload())

        assert response.status_code == 200
        data = response.json()
        assert "error" in data["message"]["content"].lower() or "intenta" in data["message"]["content"].lower()
