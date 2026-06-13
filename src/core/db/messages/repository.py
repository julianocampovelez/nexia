"""Escalation message repository with JSON file persistence."""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path


class EscalationRepository:
    """Stores escalation requests for human agent follow-up."""

    def __init__(self) -> None:
        self._json_path = Path(__file__).parent / "data.json"
        with self._json_path.open(encoding="utf-8") as f:
            self._messages: list[dict] = json.load(f)

    def create_escalation(
        self,
        customer_id: str,
        customer_name: str,
        reason: str,
        conversation_summary: str,
        phone: str = "",
    ) -> dict:
        """Creates an escalation message for a human agent.

        Returns the created escalation dict with ticket number.
        """
        ticket_number = len(self._messages) + 1
        escalation = {
            "id": f"ESC-{uuid.uuid4().hex[:8].upper()}",
            "ticket_number": f"ESC-{ticket_number:04d}",
            "customer_id": customer_id,
            "customer_name": customer_name,
            "phone": phone,
            "reason": reason,
            "conversation_summary": conversation_summary,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._messages.append(escalation)
        self._persist()
        return escalation

    def find_by_customer_id(self, customer_id: str) -> list[dict]:
        """Returns all escalations for a given customer."""
        return [m for m in self._messages if m.get("customer_id") == customer_id]

    def _persist(self) -> None:
        """Writes current messages to data.json."""
        self._json_path.write_text(
            json.dumps(self._messages, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
