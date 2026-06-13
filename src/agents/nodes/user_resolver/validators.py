"""Field validators for user registration data.

Each validator returns None if valid, or an error message string if invalid.
"""

from __future__ import annotations

import re

from src.core.db.users import UserRepository


def validate_id_number(value: str, user_repo: UserRepository, skip_uniqueness: bool = False) -> str | None:
    """Validates cédula: 4-11 numeric digits, must not exist in the system (unless skipped)."""
    cleaned = value.strip()

    if not re.fullmatch(r"\d{4,11}", cleaned):
        return "La cédula debe tener entre 4 y 11 dígitos numéricos."

    if not skip_uniqueness and user_repo.find_by_id_number(cleaned):
        return "Esta cédula ya está registrada en el sistema."

    return None


def validate_name(value: str) -> str | None:
    """Validates name: 1-100 chars, only letters, spaces, accents and ñ."""
    cleaned = value.strip()

    if not cleaned or len(cleaned) > 100:
        return "El nombre debe tener entre 1 y 100 caracteres."

    if not re.fullmatch(r"[a-záéíóúüñA-ZÁÉÍÓÚÜÑ\s]+", cleaned):
        return "El nombre solo puede contener letras, espacios, tildes y ñ."

    return None


def validate_phone(value: str) -> str | None:
    """Validates phone: exactly 10 digits, must start with 3 or 6."""
    cleaned = value.strip()

    if not re.fullmatch(r"\d{10}", cleaned):
        return "El teléfono debe tener exactamente 10 dígitos numéricos."

    if cleaned[0] not in ("3", "6"):
        return "El teléfono debe iniciar con 3 o 6."

    return None


def validate_email(value: str) -> str | None:
    """Validates email: must contain @ and have a basic valid format."""
    cleaned = value.strip()

    if "@" not in cleaned:
        return "El correo debe contener @."

    # Basic email regex
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", cleaned):
        return "El formato del correo electrónico no es válido."

    return None


def validate_extracted_fields(
    extracted: dict[str, str],
    user_repo: UserRepository,
    skip_id_uniqueness: bool = False,
) -> dict[str, str]:
    """Validates all extracted fields and returns a dict of field → error message.

    Only validates fields that are present in the extracted dict.
    Returns an empty dict if all fields are valid.

    Args:
        extracted: Dict of field_name → value to validate.
        user_repo: UserRepository instance for uniqueness checks.
        skip_id_uniqueness: If True, skips the "already exists" check on id_number.
            Use this when we already know the cedula isn't registered (registration mode).
    """
    errors: dict[str, str] = {}

    if "id_number" in extracted:
        error = validate_id_number(extracted["id_number"], user_repo, skip_uniqueness=skip_id_uniqueness)
        if error:
            errors["id_number"] = error

    if "name" in extracted:
        error = validate_name(extracted["name"])
        if error:
            errors["name"] = error

    if "phone" in extracted:
        error = validate_phone(extracted["phone"])
        if error:
            errors["phone"] = error

    if "email" in extracted:
        error = validate_email(extracted["email"])
        if error:
            errors["email"] = error

    return errors
