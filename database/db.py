"""Conexões e inicialização do SQLite para o Studio Glow."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "instance" / "studio_glow.sqlite3"


def get_database_path() -> Path:
    """Retorna o caminho configurado; permite usar caminho persistente no Render."""
    configured = os.environ.get("DATABASE_PATH")
    if configured:
        return Path(configured).expanduser().resolve()
    return DEFAULT_DB_PATH


def get_connection() -> sqlite3.Connection:
    """Abre uma conexão SQLite com chaves estrangeiras e timeout habilitados."""
    db_path = get_database_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(db_path),
        timeout=15,
        isolation_level=None,  # transações explícitas
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = NORMAL")
    return connection


def init_db() -> Path:
    """Cria o banco e aplica o schema. Pode ser executado mais de uma vez."""
    schema_path = Path(__file__).with_name("schema.sql")
    schema_sql = schema_path.read_text(encoding="utf-8")

    connection = get_connection()
    try:
        connection.executescript(schema_sql)
        connection.execute(
            """
            INSERT OR IGNORE INTO calendar_settings
                (id, is_open, closed_message, pending_expiry_minutes, timezone)
            VALUES
                (1, 1,
                 'No momento, nossa agenda está fechada. Volte em breve!',
                 20,
                 'America/Sao_Paulo')
            """
        )
        # Horários iniciais ilustrativos. Podem ser alterados pelo painel.
        default_hours = [
            (0, 1, "09:00", "18:00", "12:00", "13:00", 30, 0), # segunda
            (1, 1, "09:00", "18:00", "12:00", "13:00", 30, 0), # terça
            (2, 1, "09:00", "18:00", "12:00", "13:00", 30, 0), # quarta
            (3, 1, "09:00", "18:00", "12:00", "13:00", 30, 0), # quinta
            (4, 1, "09:00", "18:00", "12:00", "13:00", 30, 0), # sexta
            (5, 1, "09:00", "16:00", None, None, 30, 0),          # sábado
            (6, 0, None, None, None, None, 30, 0),                  # domingo
        ]
        connection.executemany(
            """
            INSERT OR IGNORE INTO business_hours
                (weekday, is_open, opening_time, closing_time,
                 break_start, break_end, slot_interval_minutes, buffer_minutes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            default_hours,
        )
    finally:
        connection.close()

    return get_database_path()


@contextmanager
def transaction(immediate: bool = False) -> Iterator[sqlite3.Connection]:
    """Fornece transação com commit/rollback automático.

    Use immediate=True ao criar ou confirmar agendamentos para serializar
    a validação de disponibilidade e evitar duas reservas concorrentes.
    """
    connection = get_connection()
    try:
        connection.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
