"""Tests para las dependencias de inyección de la API."""

from unittest.mock import AsyncMock, MagicMock

from src.agents.runtime.runtime import AgentRuntime
from src.api.bootstrap.dependencies import get_orchestrator_runtime


class TestGetOrchestratorRuntime:
    """Verifica que la dependencia extrae el runtime del app state."""

    def test_returns_runtime_from_app_state(self):
        """Retorna el runtime almacenado en request.app.state."""
        expected_runtime = AgentRuntime(graph=AsyncMock())

        mock_request = MagicMock()
        mock_request.app.state.orchestrator_runtime = expected_runtime

        result = get_orchestrator_runtime(mock_request)

        assert result is expected_runtime

    def test_returns_whatever_is_stored_in_state(self):
        """No valida el tipo — retorna lo que esté en state."""
        mock_request = MagicMock()
        mock_request.app.state.orchestrator_runtime = "not-a-runtime"

        result = get_orchestrator_runtime(mock_request)

        assert result == "not-a-runtime"
