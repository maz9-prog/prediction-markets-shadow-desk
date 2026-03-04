
from __future__ import annotations
from fastapi import APIRouter, Query
from app.storage import repositories
from app.services.market_ingestion import sync_all_markets

router = APIRouter(prefix="/markets", tags=["markets"])


@router.get("/")
async def list_markets(venue: str | None = None, limit: int = Query(100, le=500)):
    markets = repositories.get_all_markets(venue=venue)
    return {"count": len(markets[:limit]), "markets": [m.model_dump() for m in markets[:limit]]}


@router.post("/sync")
async def sync_markets():
    markets = await sync_all_markets()
    return {"synced": len(markets)}


@router.get("/{market_id}/snapshots")
async def get_snapshots(market_id: str, limit: int = Query(100, le=1000)):
    snaps = repositories.get_snapshots(market_id, limit=limit)
    return {"count": len(snaps), "snapshots": [s.model_dump() for s in snaps]}
