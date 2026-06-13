"""Schemas del nodo User Resolver.

Define la estructura de datos extraída por el LLM durante el proceso
de identificación/registro de usuarios.
"""

from pydantic import BaseModel, Field


class ExtractedUserData(BaseModel):
    """Datos de registro extraídos del mensaje del usuario.

    Solo se incluyen los campos que el usuario proporcionó explícitamente.
    Los campos no mencionados quedan como None.
    """

    nombre: str | None = Field(default=None, description="Nombre completo del usuario")
    correo: str | None = Field(default=None, description="Correo electrónico")
    cedula: str | None = Field(default=None, description="Número de cédula")
    telefono: str | None = Field(default=None, description="Número de teléfono")
