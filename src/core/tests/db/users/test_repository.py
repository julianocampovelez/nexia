"""Tests for UserRepository."""

from src.core.db.users import UserRepository


class TestUserRepository:
    """Tests for the UserRepository class."""

    def setup_method(self):
        self.repo = UserRepository()

    def test_loads_users_on_init(self):
        """Should load at least 3 users from data.json."""
        assert len(self.repo._users) >= 3

    def test_find_by_id_number_existing(self):
        """Should return user dict for a known id_number."""
        user = self.repo.find_by_id_number("1001234567")
        assert user is not None
        assert user["name"] == "Carlos Gómez"
        assert user["email"] == "carlos.gomez@email.com"
        assert user["id"] == "cli_001"
        assert user["phone"] == "3101234567"

    def test_find_by_id_number_not_found(self):
        """Should return None for unknown id_number."""
        user = self.repo.find_by_id_number("9999999999")
        assert user is None

    def test_find_by_id_existing(self):
        """Should return user dict for a known id."""
        user = self.repo.find_by_id("cli_002")
        assert user is not None
        assert user["name"] == "María López"

    def test_find_by_id_not_found(self):
        """Should return None for unknown id."""
        user = self.repo.find_by_id("cli_999")
        assert user is None

    def test_create_user(self):
        """Should append new user and return it."""
        new_user = {
            "id": "cli_100",
            "name": "Test User",
            "email": "test@example.com",
            "id_number": "5555555555",
            "phone": "3001234567",
        }
        result = self.repo.create_user(new_user)
        assert result == new_user
        assert self.repo.find_by_id_number("5555555555") == new_user
        assert self.repo.find_by_id("cli_100") == new_user

    def test_user_data_has_english_keys(self):
        """All user records should use English keys."""
        for user in self.repo._users:
            assert "name" in user
            assert "email" in user
            assert "id_number" in user
            assert "phone" in user
            assert "id" in user