"""Fixtures compartidas para tests de la API."""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from src.agents.runtime.runtime import AgentRuntime


@pytest.fixture
def mock_runtime():
    """Crea un AgentRuntime mock con graph mockeado."""
    runtime = AgentRuntime(graph=AsyncMock(), close_callback=AsyncMock())
    runtime.graph.ainvoke = AsyncMock()
    return runtime


@pytest.fixture
def client(mock_runtime):
    """TestClient con el runtime mockeado inyectado en app.state."""
    with patch("src.api.bootstrap.lifespan.create_runtime", new_callable=AsyncMock) as mock_create, \
         patch("src.api.bootstrap.lifespan.initialize_qdrant_store"), \
         patch("src.api.bootstrap.lifespan.close_qdrant_store"):
        mock_create.return_value = mock_runtime

        from src.api.bootstrap.app import create_app
        app = create_app()
        with TestClient(app) as c:
            yield c
