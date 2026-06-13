"""Tests para la creación y configuración de la app FastAPI."""

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


class TestCreateApp:
    """Verifica que create_app configura la aplicación correctamente."""

    def setup_method(self):
        """Crea un client con mocks del lifespan."""
        with patch("src.api.bootstrap.lifespan.create_runtime", new_callable=AsyncMock) as mock_create, \
             patch("src.api.bootstrap.lifespan.initialize_qdrant_store"), \
             patch("src.api.bootstrap.lifespan.close_qdrant_store"):
            from src.agents.runtime.runtime import AgentRuntime
            mock_runtime = AgentRuntime(graph=AsyncMock(), close_callback=AsyncMock())
            mock_create.return_value = mock_runtime

            from src.api.bootstrap.app import create_app
            app = create_app()
            self.client = TestClient(app).__enter__()
            self.app = app

    def teardown_method(self):
        self.client.__exit__(None, None, None)

    def test_app_title(self):
        """La app tiene el título correcto."""
        assert self.app.title == "Nexia API"

    def test_app_description(self):
        """La app tiene la descripción correcta."""
        assert "asistente inteligente" in self.app.description.lower()

    def test_cors_middleware_configured(self):
        """El middleware CORS está registrado."""
        middleware_classes = [m.cls.__name__ for m in self.app.user_middleware]
        assert "CORSMiddleware" in middleware_classes

    def test_api_v1_prefix_registered(self):
        """El router principal está montado bajo /api/v1."""
        routes = [r.path for r in self.app.routes]
        assert any("/api/v1" in route for route in routes)

    def test_openapi_schema_available(self):
        """El esquema OpenAPI está disponible."""
        response = self.client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert schema["info"]["title"] == "Nexia API"
