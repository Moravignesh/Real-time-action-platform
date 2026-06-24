from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from uuid import UUID
from decimal import Decimal

from app.db.database import get_db
from app.api.deps import get_current_user, get_current_admin
from app.models.user import User
from app.models.auction import AuctionCategory, AuctionStatus
from app.schemas.auction import AuctionCreate, AuctionUpdate, AuctionResponse, AuctionDetailResponse, AuctionFilters
from app.services.auction_service import AuctionService

router = APIRouter()


@router.post("/", response_model=AuctionResponse, status_code=201)
async def create_auction(
    data: AuctionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new auction."""
    return await AuctionService.create_auction(db, data, current_user.id)


@router.get("/", response_model=List[AuctionResponse])
async def list_auctions(
    title: Optional[str] = Query(None),
    category: Optional[AuctionCategory] = Query(None),
    status: Optional[AuctionStatus] = Query(None),
    min_price: Optional[Decimal] = Query(None),
    max_price: Optional[Decimal] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List auctions with optional filters."""
    filters = AuctionFilters(
        title=title,
        category=category,
        status=status,
        min_price=min_price,
        max_price=max_price,
        skip=skip,
        limit=limit,
    )
    return await AuctionService.get_auctions(db, filters)


@router.get("/{auction_id}", response_model=AuctionDetailResponse)
async def get_auction(
    auction_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a single auction by ID."""
    auction = await AuctionService.get_auction(db, auction_id)
    if not auction:
        raise HTTPException(status_code=404, detail="Auction not found")

    response = AuctionDetailResponse.model_validate(auction)
    response.bid_count = len(auction.bids) if auction.bids else 0
    return response


@router.put("/{auction_id}", response_model=AuctionResponse)
async def update_auction(
    auction_id: UUID,
    data: AuctionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an auction (owner or admin)."""
    return await AuctionService.update_auction(db, auction_id, data, current_user)


@router.delete("/{auction_id}", status_code=204)
async def cancel_auction(
    auction_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cancel an auction (owner or admin)."""
    await AuctionService.cancel_auction(db, auction_id, current_user)


@router.post("/{auction_id}/suspend", response_model=AuctionResponse)
async def suspend_auction(
    auction_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Admin only: suspend an auction."""
    auction = await AuctionService.suspend_auction(db, auction_id)
    return auction


@router.post("/{auction_id}/complete", response_model=AuctionResponse)
async def complete_auction(
    auction_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    """Admin only: manually complete an auction."""
    await AuctionService.complete_auction(db, auction_id)
    # Re-fetch with a fresh select so updated_at is fully loaded
    auction = await AuctionService.get_auction(db, auction_id)
    if not auction:
        raise HTTPException(status_code=404, detail="Auction not found")
    return auction