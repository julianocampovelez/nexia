"""Tests for PurchaseRepository."""

from src.core.db.purchases import PurchaseRepository


class TestPurchaseRepository:
    """Tests for the PurchaseRepository class."""

    def setup_method(self):
        self.repo = PurchaseRepository()

    def test_loads_purchases_on_init(self):
        """Should load at least 2 purchases from data.json."""
        assert len(self.repo._purchases) >= 2

    def test_find_by_customer_id_existing(self):
        """Should return all purchases for a known customer."""
        purchases = self.repo.find_by_customer_id("cli_001")
        assert len(purchases) >= 2
        for p in purchases:
            assert p["customer_id"] == "cli_001"

    def test_find_by_customer_id_not_found(self):
        """Should return empty list for unknown customer."""
        purchases = self.repo.find_by_customer_id("cli_999")
        assert purchases == []

    def test_find_by_product_id_existing(self):
        """Should return purchases containing a specific product."""
        purchases = self.repo.find_by_product_id("PROD-011")
        assert len(purchases) >= 1
        assert purchases[0]["product_name"] == "Samsung Neo QLED 65 4K"

    def test_find_by_product_id_not_found(self):
        """Should return empty list for unknown product."""
        purchases = self.repo.find_by_product_id("PROD-999")
        assert purchases == []

    def test_find_by_id_existing(self):
        """Should return purchase dict for a known id."""
        purchase = self.repo.find_by_id("PUR-001")
        assert purchase is not None
        assert purchase["product_id"] == "PROD-011"
        assert purchase["customer_id"] == "cli_001"

    def test_find_by_id_not_found(self):
        """Should return None for unknown id."""
        purchase = self.repo.find_by_id("PUR-999")
        assert purchase is None

    def test_find_by_order_id_existing(self):
        """Should return all purchases linked to an order."""
        purchases = self.repo.find_by_order_id("ord_001")
        assert len(purchases) >= 2
        for p in purchases:
            assert p["order_id"] == "ord_001"

    def test_find_by_order_id_not_found(self):
        """Should return empty list for unknown order."""
        purchases = self.repo.find_by_order_id("ord_999")
        assert purchases == []

    def test_purchase_data_has_english_keys(self):
        """All purchase records should use English keys."""
        expected_keys = {"id", "order_id", "customer_id", "product_id", "product_name",
                         "category", "purchase_date", "warranty_months",
                         "warranty_expiration_date", "quantity"}
        for purchase in self.repo._purchases:
            assert expected_keys.issubset(purchase.keys())
