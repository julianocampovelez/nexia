"""Tests for user_resolver field validators."""

from src.agents.nodes.user_resolver.validators import (
    validate_email,
    validate_id_number,
    validate_name,
    validate_phone,
)
from src.core.db.users import UserRepository


class TestValidateIdNumber:
    """Tests for cedula validation."""

    def setup_method(self):
        self.repo = UserRepository()

    def test_valid_cedula(self):
        assert validate_id_number("9999999999", self.repo) is None

    def test_too_short(self):
        error = validate_id_number("123", self.repo)
        assert error is not None
        assert "4 y 11" in error

    def test_too_long(self):
        error = validate_id_number("123456789012", self.repo)
        assert error is not None
        assert "4 y 11" in error

    def test_non_numeric(self):
        error = validate_id_number("12345abc", self.repo)
        assert error is not None

    def test_already_exists(self):
        error = validate_id_number("1001234567", self.repo)  # Carlos Gómez
        assert error is not None
        assert "ya está registrada" in error


class TestValidateName:
    """Tests for name validation."""

    def test_valid_name(self):
        assert validate_name("Julián Ocampo Vélez") is None

    def test_valid_name_with_tilde(self):
        assert validate_name("María López Ñoño") is None

    def test_empty_name(self):
        error = validate_name("")
        assert error is not None

    def test_name_with_numbers(self):
        error = validate_name("Juan123")
        assert error is not None
        assert "letras" in error

    def test_name_too_long(self):
        error = validate_name("a" * 101)
        assert error is not None
        assert "100" in error


class TestValidatePhone:
    """Tests for phone validation."""

    def test_valid_phone_starts_with_3(self):
        assert validate_phone("3101234567") is None

    def test_valid_phone_starts_with_6(self):
        assert validate_phone("6041234567") is None

    def test_too_short(self):
        error = validate_phone("310123")
        assert error is not None
        assert "10 dígitos" in error

    def test_too_long(self):
        error = validate_phone("31012345678")
        assert error is not None

    def test_wrong_prefix(self):
        error = validate_phone("1234567890")
        assert error is not None
        assert "3 o 6" in error

    def test_non_numeric(self):
        error = validate_phone("310abc4567")
        assert error is not None


class TestValidateEmail:
    """Tests for email validation."""

    def test_valid_email(self):
        assert validate_email("user@example.com") is None

    def test_valid_email_subdomain(self):
        assert validate_email("user@mail.example.co") is None

    def test_no_at_sign(self):
        error = validate_email("userexample.com")
        assert error is not None
        assert "@" in error

    def test_no_domain(self):
        error = validate_email("user@")
        assert error is not None

    def test_no_tld(self):
        error = validate_email("user@example")
        assert error is not None
