"""Order repository with in-memory mock storage backed by data.json."""

import json
from pathlib import Path


class OrderRepository:
    """CRUD operations on mock order data loaded from data.json."""

    def __init__(self) -> None:
        json_path = Path(__file__).parent / "data.json"
        with json_path.open(encoding="utf-8") as f:
            self._orders: list[dict] = json.load(f)

    def find_by_customer_id(self, customer_id: str) -> list[dict]:
        """Returns all orders for a given customer_id."""
        return [o for o in self._orders if o.get("customer_id") == customer_id]

    def find_by_numero_pedido(self, numero_pedido: str) -> dict | None:
        """Finds a single order by its numero_pedido."""
        for order in self._orders:
            if order.get("numero_pedido") == numero_pedido:
                return order
        return None

    def find_by_id(self, order_id: str) -> dict | None:
        """Finds a single order by its id."""
        for order in self._orders:
            if order.get("id") == order_id:
                return order
        return None
