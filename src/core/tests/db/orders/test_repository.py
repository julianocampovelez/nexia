"""Tests for OrderRepository."""

from src.core.db.orders import OrderRepository


class TestOrderRepository:
    """Tests for the OrderRepository class."""

    def setup_method(self):
        self.repo = OrderRepository()

    def test_loads_orders_on_init(self):
        """Should load at least 1 order from data.json."""
        assert len(self.repo._orders) >= 1

    def test_find_by_customer_id_existing(self):
        """Should return all orders for a known customer."""
        orders = self.repo.find_by_customer_id("cli_001")
        assert len(orders) >= 1
        for o in orders:
            assert o["customer_id"] == "cli_001"

    def test_find_by_customer_id_not_found(self):
        """Should return empty list for unknown customer."""
        orders = self.repo.find_by_customer_id("cli_999")
        assert orders == []

    def test_find_by_order_number_existing(self):
        """Should return order dict for a known order_number."""
        order = self.repo.find_by_order_number("NX-2026-0001")
        assert order is not None
        assert order["id"] == "ord_001"
        assert order["customer_id"] == "cli_001"
        assert order["status"] == "in_transit"

    def test_find_by_order_number_not_found(self):
        """Should return None for unknown order_number."""
        order = self.repo.find_by_order_number("NX-0000-0000")
        assert order is None

    def test_find_by_id_existing(self):
        """Should return order dict for a known id."""
        order = self.repo.find_by_id("ord_001")
        assert order is not None
        assert order["order_number"] == "NX-2026-0001"

    def test_find_by_id_not_found(self):
        """Should return None for unknown id."""
        order = self.repo.find_by_id("ord_999")
        assert order is None

    def test_order_data_has_english_keys(self):
        """All order records should use English keys."""
        expected_keys = {"id", "order_number", "customer_id", "status",
                         "created_at", "estimated_delivery", "delivery_address",
                         "total", "items"}
        for order in self.repo._orders:
            assert expected_keys.issubset(order.keys())

    def test_order_items_have_english_keys(self):
        """All order items should use English keys."""
        expected_item_keys = {"product_id", "name", "category", "brand",
                              "quantity", "unit_price", "subtotal"}
        for order in self.repo._orders:
            for item in order["items"]:
                assert expected_item_keys.issubset(item.keys())
