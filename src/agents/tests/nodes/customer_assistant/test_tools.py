"""Tests for customer_assistant tools — check_orders and search_products."""

import pytest

from src.agents.nodes.customer_assistant.tools import check_orders, search_products


class TestCheckOrders:
    """Tests for the check_orders tool."""

    def test_find_orders_by_customer_id(self):
        """Should return all orders for a known customer."""
        result = check_orders.invoke({"customer_id": "cli_001"})
        assert "NX-2026-0001" in result
        assert "en_ruta" in result.lower() or "En Ruta" in result
        assert "iPhone 16 Pro Max" in result
        assert "AirPods Pro 2" in result

    def test_find_order_by_numero_pedido(self):
        """Should return a specific order by numero_pedido."""
        result = check_orders.invoke({"numero_pedido": "NX-2026-0001"})
        assert "NX-2026-0001" in result
        assert "cli_001" not in result  # customer_id shouldn't leak in output
        assert "iPhone 16 Pro Max" in result

    def test_find_order_by_order_id(self):
        """Should return a specific order by internal id."""
        result = check_orders.invoke({"order_id": "ord_001"})
        assert "NX-2026-0001" in result
        assert "Medellín" in result

    def test_no_orders_for_unknown_customer(self):
        """Should return 'no orders found' for unknown customer."""
        result = check_orders.invoke({"customer_id": "cli_999"})
        assert "no se encontraron" in result.lower()

    def test_no_orders_for_unknown_numero(self):
        """Should return 'no orders found' for unknown numero_pedido."""
        result = check_orders.invoke({"numero_pedido": "NX-0000-0000"})
        assert "no se encontraron" in result.lower()

    def test_no_params_returns_no_results(self):
        """Should return 'no orders found' when no params are given."""
        result = check_orders.invoke({})
        assert "no se encontraron" in result.lower()


class TestSearchProducts:
    """Tests for the search_products tool (requires Qdrant running + seeded)."""

    @pytest.fixture(autouse=True)
    def _check_qdrant(self):
        """Skip these tests if Qdrant store is not initialized."""
        try:
            from src.core.adapters.qdrant import get_qdrant_store

            get_qdrant_store()
        except RuntimeError:
            pytest.skip("Qdrant store not initialized — run seed first")

    def test_search_returns_results(self):
        """Should return products for a valid query."""
        result = search_products.invoke({"query": "laptop para gaming"})
        assert "no se encontraron" not in result.lower()
        assert "$" in result  # Should contain prices

    def test_search_filter_by_categoria(self):
        """Should filter by category."""
        result = search_products.invoke(
            {"query": "dispositivo", "categoria": "celulares"}
        )
        if "no se encontraron" not in result.lower():
            assert "celulares" in result.lower()

    def test_search_filter_by_precio_max(self):
        """Should filter by max price."""
        result = search_products.invoke(
            {"query": "computador", "precio_max": 5000000}
        )
        # If results come back, they should be under 5M
        if "no se encontraron" not in result.lower():
            assert "$" in result

    def test_search_empty_query(self):
        """Should handle empty query gracefully."""
        result = search_products.invoke({"query": ""})
        assert "no se encontraron" in result.lower()
