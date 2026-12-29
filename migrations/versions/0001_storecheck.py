"""create StoreCheck schema

Revision ID: 0001_storecheck
Revises:
Create Date: 2026-12-24
"""
from __future__ import annotations

from pathlib import Path

from alembic import op


revision = "0001_storecheck"
down_revision = None
branch_labels = None
depends_on = None

SQL_FILE = Path(__file__).resolve().parents[1] / "001_storecheck.sql"


def upgrade() -> None:
    sql = SQL_FILE.read_text(encoding="utf-8")
    for statement in sql.split(";"):
        if statement.strip():
            op.execute(statement)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS inspections")
    op.execute("DROP TABLE IF EXISTS categories")
    op.execute("DROP TABLE IF EXISTS stores")
    op.execute("DROP TABLE IF EXISTS regions")
