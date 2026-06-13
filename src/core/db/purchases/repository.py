"""Purchase repository with in-memory mock storage backed by data.json."""

import json
from pathlib import Path


class PurchaseRepository:
    """CRUD operations on mock purchase data loaded from data.json."""

    def __init__(self) -> None:
        json_path = Path(__file__).parent / "data.json"
        with json_path.open(encoding="utf-8") as f:
            self._purchases: list[dict] = json.load(f)

    def find_by_customer_id(self, customer_id: str) -> list[dict]:
        """Returns all purchases for a given customer_id."""
        return [p for p in self._purchases if p.get("customer_id") == customer_id]

    def find_by_product_id(self, product_id: str) -> list[dict]:
        """Returns all purchases for a given product_id."""
        return [p for p in self._purchases if p.get("product_id") == product_id]

    def find_by_id(self, purchase_id: str) -> dict | None:
        """Finds a single purchase by its id."""
        for purchase in self._purchases:
            if purchase.get("id") == purchase_id:
                return purchase
        return None

    def find_by_order_id(self, order_id: str) -> list[dict]:
        """Returns all purchases linked to a given order_id."""
        return [p for p in self._purchases if p.get("order_id") == order_id]
