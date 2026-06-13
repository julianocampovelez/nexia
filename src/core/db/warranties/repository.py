"""Warranty repository with in-memory storage and JSON file persistence."""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


class WarrantyRepository:
    """CRUD operations on warranty claim tickets."""

    def __init__(self) -> None:
        self._json_path = Path(__file__).parent / "data.json"
        with self._json_path.open(encoding="utf-8") as f:
            self._claims: list[dict] = json.load(f)

    def create_claim(
        self,
        customer_id: str,
        customer_name: str,
        product_id: str,
        product_name: str,
        purchase_id: str,
        issue_description: str,
    ) -> dict:
        """Creates a new warranty claim ticket and persists it.

        Returns the created claim dict with generated id and ticket number.
        """
        claim_number = len(self._claims) + 1
        claim = {
            "id": f"WRN-{uuid.uuid4().hex[:8].upper()}",
            "ticket_number": f"GAR-{claim_number:04d}",
            "customer_id": customer_id,
            "customer_name": customer_name,
            "product_id": product_id,
            "product_name": product_name,
            "purchase_id": purchase_id,
            "issue_description": issue_description,
            "status": "open",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self._claims.append(claim)
        self._persist()
        return claim

    def find_by_customer_id(self, customer_id: str) -> list[dict]:
        """Returns all warranty claims for a given customer."""
        return [c for c in self._claims if c.get("customer_id") == customer_id]

    def find_by_id(self, claim_id: str) -> dict | None:
        """Finds a claim by its id."""
        for claim in self._claims:
            if claim.get("id") == claim_id:
                return claim
        return None

    def find_by_ticket_number(self, ticket_number: str) -> dict | None:
        """Finds a claim by its ticket number."""
        for claim in self._claims:
            if claim.get("ticket_number") == ticket_number:
                return claim
        return None

    def _persist(self) -> None:
        """Writes current claims to data.json."""
        self._json_path.write_text(
            json.dumps(self._claims, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
