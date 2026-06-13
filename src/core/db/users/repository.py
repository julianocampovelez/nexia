"""User repository with in-memory storage backed by data.json with file persistence."""

import json
from pathlib import Path


class UserRepository:
    """CRUD operations on user data loaded from data.json.

    Data is kept in memory for fast reads and persisted to the JSON file
    on writes so that new registrations survive server restarts.
    """

    def __init__(self) -> None:
        self._json_path = Path(__file__).parent / "data.json"
        with self._json_path.open(encoding="utf-8") as f:
            self._users: list[dict] = json.load(f)

    def find_by_id_number(self, id_number: str) -> dict | None:
        """Search for a user by id_number. Returns the user dict or None."""
        for user in self._users:
            if user.get("id_number") == id_number:
                return user
        return None

    def find_by_id(self, user_id: str) -> dict | None:
        """Search for a user by id. Returns the user dict or None."""
        for user in self._users:
            if user.get("id") == user_id:
                return user
        return None

    def create_user(self, data: dict) -> dict:
        """Append a new user to the list and persist to data.json."""
        self._users.append(data)
        self._persist()
        return data

    def _persist(self) -> None:
        """Writes the current user list to data.json."""
        self._json_path.write_text(
            json.dumps(self._users, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
