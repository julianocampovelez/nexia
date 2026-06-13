"""Script para limpiar la base de datos de checkpoints.

Ejecutar desde la raíz del proyecto:
    python scripts/clear_checkpoints.py

Elimina el archivo SQLite de checkpoints usado por LangGraph
para persistir el estado de las conversaciones.
"""

import sys
from pathlib import Path

# Ruta por defecto (misma que usa el proyecto)
DEFAULT_DB_PATH = Path.cwd() / "checkpoints.db"


def main() -> None:
    db_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB_PATH

    if not db_path.exists():
        print(f"No se encontró el archivo: {db_path}")
        print("No hay nada que limpiar.")
        return

    size = db_path.stat().st_size
    db_path.unlink()

    # Eliminar archivos auxiliares de SQLite si existen
    for suffix in ("-wal", "-shm", "-journal"):
        aux = db_path.with_name(db_path.name + suffix)
        if aux.exists():
            aux.unlink()

    print(f"Checkpoints eliminados: {db_path} ({size / 1024:.1f} KB)")
    print("La próxima ejecución creará una base de datos limpia.")


if __name__ == "__main__":
    main()
