
from __future__ import annotations
from fastapi import APIRouter
from app.services.portfolio_engine import get_portfolio_summary, mark_all_to_market
from app.storage import repositories

router = APIRouter(prefix="/positions", tags=["positions"])


@router.get("/")
async def list_positions():
    positions = repositories.get_all_positions()
    return {"count": len(positions), "positions": [p.model_dump() for p in positions]}


@router.get("/open")
async def open_positions():
    positions = repositories.get_open_positions()
    return {"count": len(positions), "positions": [p.model_dump() for p in positions]}


@router.get("/summary")
async def portfolio_summary():
    return get_portfolio_summary()


@router.post("/mark-to-market")
async def mark_to_market():
    positions = mark_all_to_market()
    return {"updated": len(positions)}
