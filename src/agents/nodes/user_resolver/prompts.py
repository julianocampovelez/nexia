"""Prompts del nodo User Resolver."""

EXTRACTION_PROMPT = """Extrae los campos de registro del mensaje del usuario.
Devuelve un objeto JSON solo con los campos encontrados. Campos posibles: nombre, telefono, cedula, correo.
Solo incluye campos que el usuario haya proporcionado explícitamente. Devuelve {} si no se encuentran campos de registro.
Ejemplo: {{"nombre": "Juan Pérez", "cedula": "1234567890"}}"""
