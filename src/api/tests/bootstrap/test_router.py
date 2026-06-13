"""Tests para el router principal de la API."""

from src.api.bootstrap.router import api_router


class TestApiRouter:
    """Verifica la configuración del router principal."""

    def test_chat_router_registered(self):
        """El módulo chat está registrado en el router principal."""
        route_paths = [route.path for route in api_router.routes]
        assert any("/chat" in path for path in route_paths)

    def test_chat_router_has_prefix(self):
        """El router de chat tiene el prefijo correcto."""
        route_paths = [route.path for route in api_router.routes]
        assert "/chat/{id}" in route_paths

    def test_chat_router_has_tag(self):
        """Las rutas de chat tienen el tag 'chat'."""
        for route in api_router.routes:
            if hasattr(route, "tags") and "/chat" in route.path:
                assert "chat" in route.tags
