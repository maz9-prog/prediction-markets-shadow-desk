
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.logging import setup_logging
from app.storage.db import init_db
from app.services.reporting_service import generate_daily_research_note, generate_full_report

if __name__ == "__main__":
    setup_logging()
    init_db()
    note = generate_daily_research_note()
    print(f"Research note generated for {note.date}")
    path = generate_full_report()
    print(f"Full report saved to {path}")
