"""Script para poblar la colección Qdrant con datos de productos.

Ejecutar desde la raíz del proyecto:
    python scripts/seed_qdrant.py

Opciones:
    --force    Recrea la colección aunque ya exista
"""

import sys
from pathlib import Path

# Asegurar que el proyecto esté en el path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.core.adapters.qdrant.lifecycle import seed_qdrant_knowledge  # noqa: E402


def main() -> None:
    force = "--force" in sys.argv
    print(f"Seeding Qdrant (force={force})...")
    count = seed_qdrant_knowledge(force_reseed=force)
    if count:
        print(f"✓ {count} productos insertados en Qdrant.")
    else:
        print("Colección ya existe — no se re-pobló. Usa --force para recrear.")


if __name__ == "__main__":
    main()
