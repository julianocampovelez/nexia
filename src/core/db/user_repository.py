"""User repository with in-memory mock storage backed by users.json."""

import json
from pathlib import Path


class UserRepository:
    """CRUD operations on mock user data loaded from users.json."""

    def __init__(self) -> None:
        json_path = Path(__file__).parent / "users.json"
        with json_path.open(encoding="utf-8") as f:
            self._users: list[dict] = json.load(f)

    def find_by_cedula(self, cedula: str) -> dict | None:
        """Search for a user by cedula. Returns the user dict or None."""
        for user in self._users:
            if user.get("cedula") == cedula:
                return user
        return None

    def create_user(self, data: dict) -> dict:
        """Append a new user to the in-memory list and return it."""
        self._users.append(data)
        return data
