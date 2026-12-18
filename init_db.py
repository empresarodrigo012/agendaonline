"""Inicializa o banco SQLite do Studio Glow.

Uso:
    python init_db.py
"""

from database import init_db


if __name__ == "__main__":
    path = init_db()
    print(f"Banco SQLite inicializado em: {path}")
