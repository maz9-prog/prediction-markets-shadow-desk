
from __future__ import annotations
from fastapi import APIRouter, Query
from app.services.signal_engine import generate_all_signals
from app.storage import repositories

router = APIRouter(prefix="/signals", tags=["signals"])


@router.get("/")
async def list_signals(limit: int = Query(50, le=200)):
    signals = repositories.get_recent_signals(limit=limit)
    return {"count": len(signals), "signals": [s.model_dump() for s in signals]}


@router.post("/generate")
async def generate_signals():
    signals = generate_all_signals()
    return {"generated": len(signals), "signals": [s.model_dump() for s in signals]}
