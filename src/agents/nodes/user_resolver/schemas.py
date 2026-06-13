"""User Resolver node schemas.

Defines the data structure extracted by the LLM during the
user identification/registration process.
"""

from pydantic import BaseModel, Field


class ExtractedUserData(BaseModel):
    """Registration data extracted from the user message.

    Only fields explicitly provided by the user are included.
    Fields not mentioned remain as None.
    """

    nombre: str | None = Field(default=None, description="User full name")
    correo: str | None = Field(default=None, description="Email address")
    cedula: str | None = Field(default=None, description="ID number (cédula)")
    telefono: str | None = Field(default=None, description="Phone number")
