
from __future__ import annotations
from fastapi import APIRouter
from app.services.reporting_service import generate_daily_research_note, generate_full_report
from app.services.analytics_service import compute_performance_report, generate_spread_summary
from app.storage import repositories

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/performance")
async def performance_report():
    report = compute_performance_report()
    return report.model_dump()


@router.get("/spreads")
async def spread_summary():
    return generate_spread_summary()


@router.post("/research-note")
async def research_note():
    note = generate_daily_research_note()
    return note.model_dump()


@router.post("/full")
async def full_report():
    path = generate_full_report()
    return {"report_path": path}


@router.get("/journal")
async def journal():
    entries = repositories.get_journal_entries(limit=50)
    return {"count": len(entries), "entries": [e.model_dump() for e in entries]}
