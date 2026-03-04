
from __future__ import annotations

from app.storage.db import init_db


def run_migrations() -> None:
    init_db()
