"""Order repository with in-memory storage and JSON file persistence."""

import json
from pathlib import Path


class OrderRepository:
    """CRUD operations on order data loaded from data.json."""

    def __init__(self) -> None:
        self._json_path = Path(__file__).parent / "data.json"
        with self._json_path.open(encoding="utf-8") as f:
            self._orders: list[dict] = json.load(f)

    def find_by_customer_id(self, customer_id: str) -> list[dict]:
        """Returns all orders for a given customer_id."""
        return [o for o in self._orders if o.get("customer_id") == customer_id]

    def find_by_order_number(self, order_number: str) -> dict | None:
        """Finds a single order by its order_number."""
        for order in self._orders:
            if order.get("order_number") == order_number:
                return order
        return None

    def find_by_id(self, order_id: str) -> dict | None:
        """Finds a single order by its id."""
        for order in self._orders:
            if order.get("id") == order_id:
                return order
        return None

    def update_delivery_address(self, order_number: str, new_address: str) -> dict | None:
        """Updates the delivery address of an order. Returns the updated order or None."""
        for order in self._orders:
            if order.get("order_number") == order_number:
                order["delivery_address"] = new_address
                self._persist()
                return order
        return None

    def _persist(self) -> None:
        """Writes current orders to data.json."""
        self._json_path.write_text(
            json.dumps(self._orders, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
