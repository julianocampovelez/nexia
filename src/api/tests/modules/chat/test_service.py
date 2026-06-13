"""Tests para el servicio de chat."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from src.agents.runtime.runtime import AgentRuntime
from src.api.modules.chat.schemas import MessageRequest, MessageResponse
from src.api.modules.chat.service import ChatService


@pytest.fixture
def service():
    """Instancia limpia del ChatService."""
    return ChatService()


@pytest.fixture
def mock_runtime():
    """AgentRuntime con graph mockeado."""
    runtime = AgentRuntime(graph=AsyncMock())
    return runtime


@pytest.fixture
def sample_request():
    """MessageRequest válido de ejemplo."""
    return MessageRequest(
        id="msg-123",
        content="Quiero ver celulares",
        sender="user",
        timestamp=datetime(2024, 6, 15, 10, 30, tzinfo=timezone.utc),
    )


class TestChatServiceProcessMessage:
    """Tests del método process_message."""

    @pytest.mark.asyncio
    async def test_returns_message_response(self, service, mock_runtime, sample_request):
        """Retorna un MessageResponse válido."""
        mock_runtime.graph.ainvoke.return_value = {
            "messages": [AsyncMock(content="Tenemos varios celulares disponibles")]
        }

        result = await service.process_message(mock_runtime, "conv-1", sample_request)

        assert isinstance(result, MessageResponse)
        assert result.sender == "agent"
        assert result.content == "Tenemos varios celulares disponibles"

    @pytest.mark.asyncio
    async def test_invokes_graph_with_correct_config(self, service, mock_runtime, sample_request):
        """Invoca el grafo con el thread_id correcto."""
        mock_runtime.graph.ainvoke.return_value = {
            "messages": [AsyncMock(content="OK")]
        }

        await service.process_message(mock_runtime, "conv-abc", sample_request)

        mock_runtime.graph.ainvoke.assert_called_once()
        call_args = mock_runtime.graph.ainvoke.call_args
        assert call_args[1]["config"]["configurable"]["thread_id"] == "conv-abc"

    @pytest.mark.asyncio
    async def test_passes_user_content_as_human_message(self, service, mock_runtime, sample_request):
        """Pasa el contenido del usuario como HumanMessage."""
        mock_runtime.graph.ainvoke.return_value = {
            "messages": [AsyncMock(content="OK")]
        }

        await service.process_message(mock_runtime, "conv-1", sample_request)

        call_args = mock_runtime.graph.ainvoke.call_args
        state = call_args[0][0]
        assert len(state["messages"]) == 1
        assert state["messages"][0].content == "Quiero ver celulares"

    @pytest.mark.asyncio
    async def test_extracts_last_message_from_result(self, service, mock_runtime, sample_request):
        """Extrae el último mensaje del resultado del grafo."""
        msg1 = AsyncMock(content="Primer mensaje")
        msg2 = AsyncMock(content="Respuesta final del agente")
        mock_runtime.graph.ainvoke.return_value = {"messages": [msg1, msg2]}

        result = await service.process_message(mock_runtime, "conv-1", sample_request)

        assert result.content == "Respuesta final del agente"

    @pytest.mark.asyncio
    async def test_returns_fallback_on_exception(self, service, mock_runtime, sample_request):
        """Retorna mensaje de error cuando el grafo falla."""
        mock_runtime.graph.ainvoke.side_effect = RuntimeError("Graph failed")

        result = await service.process_message(mock_runtime, "conv-1", sample_request)

        assert "error" in result.content.lower() or "intenta de nuevo" in result.content.lower()
        assert result.sender == "agent"

    @pytest.mark.asyncio
    async def test_response_has_uuid_id(self, service, mock_runtime, sample_request):
        """La respuesta tiene un id UUID válido."""
        mock_runtime.graph.ainvoke.return_value = {
            "messages": [AsyncMock(content="OK")]
        }

        result = await service.process_message(mock_runtime, "conv-1", sample_request)

        # UUID v4 tiene 36 caracteres con guiones
        assert len(result.id) == 36
        assert result.id.count("-") == 4

    @pytest.mark.asyncio
    async def test_response_has_utc_timestamp(self, service, mock_runtime, sample_request):
        """La respuesta tiene un timestamp UTC."""
        mock_runtime.graph.ainvoke.return_value = {
            "messages": [AsyncMock(content="OK")]
        }

        result = await service.process_message(mock_runtime, "conv-1", sample_request)

        assert result.timestamp.tzinfo is not None
