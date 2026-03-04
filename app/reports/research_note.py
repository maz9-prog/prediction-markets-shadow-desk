
from __future__ import annotations

from app.services.reporting_service import generate_daily_research_note


def generate() -> str:
    note = generate_daily_research_note()
    return f"Research note for {note.date} generated successfully."


if __name__ == "__main__":
    print(generate())
